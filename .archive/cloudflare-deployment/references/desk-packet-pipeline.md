# Desk Cycle Trigger & Packet Contract (local Fib Station ⇄ alpaca-1/2/3)

Who builds a desk's cycle inputs, what starts its cycle, and how to prove which
leg is live. Read with `references/desk-cascade-scheduling.md` (desk-side cycle
detail).

## Ownership

- The local Fib Station server (`scripts/windows_fib_station_server.py`, port
  5000) builds every packet in deterministic Python. Packet bytes never come
  from a model turn and the schedule is never chosen by an LLM — keep it that
  way.
- Desk Workers own analysis, decision, execution and the risk gates. They do
  not gather their own cycle inputs: they read `server_preflight_packet` out of
  in-memory DO state.
- Three independent desk schedules are preserved: offsets 0/20/40 s, stock
  cadence 120 s, crypto cadence 180 s.

## Deterministic cadence (server side)

`overseer/preflight_cadence.py` → `PreflightCadence`

- `target = floor(epoch_seconds / cadence) * cadence + offset` per desk;
  `due()` returns a desk when `target - lead(15s) <= now < target`, once per slot
  (`_seen_slots`, pruned to a 2-minute window).
- Cadence constants `STOCK_CADENCE_SECONDS=120` / `CRYPTO_CADENCE_SECONDS=180`
  MUST match the desk's `CASCADE_INTERVAL_MS` / `CRYPTO_CADENCE_S`, and the
  offsets must match `CASCADE_OFFSET_MS`.
- `request(desk)` queues an account-stream-driven refresh, deliberately
  independent of the wall-clock lead window.
- `metadata()` is embedded into the packet's `timing` as `nextWorkerAlarmAt` —
  the inspectable scheduling evidence for a given packet.

`overseer/researcher_packets.py` → `run_packet_cycle()`: due desks → materialize
→ dispatch → ACK sweep → one JSONL run record.

`windows_fib_station_server.py`

- `_start_daily_performance_supervisor()` builds `PreflightPacketStore` +
  `PreflightCadence` and starts the `worker-preflight-packets` daemon (tick
  `FIB_PREFLIGHT_TICK_SECONDS`, default 1 s).
- `_materialize_preflight_packets()` inputs per desk: shared market view, that
  desk's Worker account snapshot, broker clock, research insight, premarket
  research, daily-journal context, cadence timing.
- **Only `trigger == "scheduled_lead_window"` queues a push.** `startup` and
  `account_stream` triggers only cache (`delivery.state == "cached"`) — an
  account-stream refresh alone never delivers a packet.
- `_dispatch_preflight_packet_pushes()` sends at `target_at`, drops at
  `deadline = target + 30 s`, and records an ACK expectation in
  `PacketAckLedger` (observability only — never retries, never places an order).

## Packet contract (schemaVersion 2)

Desk acceptance gate: `deskId` equals the desk, `schemaVersion === 2`, parseable
`generated_at`, `state === "ready"`, `expiresAt` in the future; id is
`packetId = sha256(body)`. Anything else is rejected and journaled as
`bridge_reject`.

Carried sections: `sharedMarket{equity,crypto,news,sentiment,marketBreadth,externalIntelligence,latestQuotes,symbolContexts,fibonacciAndPatterns}`,
`accountCache{account,positions,orders,fills,health}`, `calendar{equityClock}`,
`dailyContext`, `researchInsight`, `premarketResearch`, `timing`,
`constraints{executionAuthority,serverOrderSubmission,freshPacketRequired,expiredPacketMustBeRejected}`,
`dataGaps[]`. The push adds `strategySkillContext` (digest of local Hermes
trading skills), which never exists in a packet read off disk.

Any `dataGaps` entry flips `state` to `degraded`, and the desk's
`snapshotFromPreflight` deliberately does no Alpaca REST fallback: stale or
missing account/calendar means the cycle fails closed, never a fabricated
snapshot.

## Transport legs — which one actually starts a cycle

| Leg | Direction / route | Effect |
|---|---|---|
| WSS `/bridge` `send_protocol("packet.push", …)` | server → Worker DO socket | **the only cycle trigger**; the desk runs its cycle with `payload.mode` |
| `POST https://fib-alpaca-N-agent…/internal/preflight` (`x-desk-bridge-token`) | server → Worker, plain HTTPS | caches the packet only (`state:"stored"`), no cycle |
| `GET /api/worker/preflight?deskId=` (`x-fib-preflight-token`) | Worker → local server | worker-side pull; needs a public URL for the desktop server, so unusable as-is |
| `POST /internal/cycle` | any caller → DO | calls `requestPacket()`, which waits for the answer back over the socket |

Every protocol verb is handled by one function,
`handlePacketProtocol(kind, payload, socket)`; it writes rejects/acks through
`socket.send`. An HTTPS delivery path must reuse that function with a no-op
socket shim instead of forking the validation logic.

## "No desk cycles at all" — diagnosis ladder

1. `curl -s 127.0.0.1:5000/api/health` → `worker_ingress.connected_workers` /
   `expected_workers`. `0/3` means nothing can deliver a packet; stop looking at
   the desks and fix the link.
2. Read the server's startup stderr for opt-in gates:
   `[worker-ingress] disabled (set FIB_AGENT_LINK_ENABLED=1 to opt in)`,
   `[shared-market-streams] disabled`, `[persistent-jobs] disabled`, and the
   positive twin `[worker-ingress] receive-only Worker links started`.
   `FIB_AGENT_LINK_ENABLED=0` in `.env` kills all three Worker links.
3. Bracket when a flag flipped: compare `.env` mtime against the rotated
   `logs/fib-station-server*.err*.log` timestamps — each contains the startup
   lines for that boot, so the flip sits between two of them.
4. Confirm packets are still built: `state/logs/overseer/researcher-packet-runs.jsonl`.
   `{"state":"ok"}` with `delivery:{"queued":N,"delivered":[]}` reads
   "built, never delivered"; all-`idle` reads "nothing was even due".
5. Read the deployed bundle's guard (see SKILL.md) to learn whether the cron
   path could have armed at all.

Env gates and the packet pipeline are read at process start — restart Fib
Station after changing them.

Multi-hundred-MB JSONL (e.g. that run ledger): reverse-scan in `execute_code`
(seek from EOF in ~4–8 MB blocks, split on `\n`, keep tail lines, stop after a
couple hundred thousand) instead of `tail`, which cannot answer "when did the
last non-idle run happen".

## Rules for changing this pipeline

- **Report first.** When asked to change desk scheduling or packet delivery,
  produce the verified mapping (cron → desk → trigger → packet → transport,
  with the evidence behind each claim) BEFORE editing code.
- Scheduling and packet bytes stay deterministic Python; no LLM decides when a
  desk runs or what its packet contains.
- Preserve the three independent desk schedules, their offsets, and all
  risk/trading logic (stops, sizing, exits). A transport refactor must not touch
  them.
- Prefer restoring an existing leg over adding a new one — re-enabling a config
  gate is a smaller diff than a new route, and the WS leg already carries
  `packet.push`.
