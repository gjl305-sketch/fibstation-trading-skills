# Desk Worker 60s Cascade — Scheduling + 11-Step Cycle

**Current owner of the trigger: the local Fib Station server.** The desk
Workers are stateless (owner directive) — `scheduled()` returns before arming
anything, and `/internal/cascade-arm` / `/internal/crypto-arm` answer
`{"state":"disabled","reason":"stateless_desk_no_do_alarms"}`. The only verb
that starts a cycle is an inbound `packet.push` over the WSS `/bridge` socket.
See `references/desk-packet-pipeline.md` for the packet contract and the
no-cycles diagnosis ladder.

The DO-alarm cascade below is the **failsafe path**, live only when
`SERVER_PACKET_PUSH="false"` is set explicitly. It still matters because CF cron
is minute-granular and would fire all desks at :00 in parallel; sub-minute
stagger needs alarms. The server reproduces the same offsets in its lead window
instead (`overseer/preflight_cadence.py`).

## Why alarms for the stagger

- CF cron granularity is 1 minute — cannot express 20s offsets.
- DO `storage.setAlarm()` fires at sub-second precision, so each desk can run
  at its own offset inside the minute.
- This gives a 60s per-desk cadence with 20s stagger: alpaca-1@0s,
  alpaca-2@20s, alpaca-3@40s. Desks never run in parallel → no cross-desk broker order conflicts.
- A `CASCADE_STAGGER_MS` env var controls the stagger (default 20_000).
  It is applied in the alarm handler and cascade-arm route so alarms
  land on a phase-aligned grid, not at `now + fixed_delay` which drifts.

## Wrangler config per desk

```jsonc
{
  "triggers": { "crons": ["* 13-20 * * 1-5"] },   // deployed value; `* * * * *` was the earlier always-on tick
  "vars": {
    "DESK_ID": "alpaca-1",
    "CASCADE_OFFSET_MS": "0",      // alpaca-2: "20000", alpaca-3: "40000"
        "CASCADE_STAGGER_MS": "20000",  // stagger between desk arms; drives phase-aligned alarm grid
        "CASCADE_INTERVAL_MS": "120000"   // deployed stock cadence; must equal PreflightCadence STOCK_CADENCE_SECONDS
  },
  "observability": {
    "enabled": true,
    "traces": { "enabled": true, "head_sampling_rate": 0.05 }
  }
}
```

## The arm → alarm → cycle path

1. `scheduled()` (cron minute tick) POSTs `/internal/cascade-arm` with the
   bridge token.
2. `handleRequest` route `cascade-arm` reads `CASCADE_OFFSET_MS` and calls
   `state.storage.setAlarm(now + offset)` when no alarm is pending; if an
   alarm is already pending it re-schedules at `now + interval` (keeps cadence
   after a missed tick).
3. `alarm()` runs `runCycle()` and re-arms with **phase-aligned scheduling**: computes `phase = offset % cadence`, then `target = floor((now - phase) / cadence) * cadence + phase + cadence`. This keeps alarms on a fixed grid (a1@0s, a2@20s, a3@40s) regardless of when the cycle actually runs — no drift accumulation. Always re-arm in a try/catch so storage failure cannot kill the loop.
4. Cycle dedupe guard still applies (`CYCLE_DEDUPE_WINDOW_MS` ~60s) in case
   `scheduled()` and an alarm both land — the alarm is authoritative.

Phase-aligned re-arm formula (from `_computeTarget()` / inline):
```ts
const cadence = mode === "crypto" ? Math.max(30_000, CRYPTO_CADENCE_S * 1000) : interval;
const offset = Math.max(0, Number(this.env.CASCADE_OFFSET_MS) || CASCADE_DEFAULT_OFFSET_MS);
const phase = offset % cadence;
const target = Math.floor((Date.now() - phase) / cadence) * cadence + phase + cadence;
await this.state.storage.setAlarm(target);
```

Route skeleton:

```ts
if (url.pathname === "/internal/cascade-arm" && request.method === "POST") {
  if (!authorized(request, this.env)) return json({ error: "bridge_token_required" }, 401);
  const interval = Math.max(30_000, Number(this.env.CASCADE_INTERVAL_MS) || 60_000);
  const offset = Math.max(0, Math.min(interval - 1, Number(this.env.CASCADE_OFFSET_MS) || 0));
  const pending = await this.state.storage.getAlarm();
  const now = Date.now();
  // Phase-aligned target: lands on the 60s grid aligned to this desk's offset.
  // Pending alarm already in the future? Keep it (don't reset the cadence).
  const cadence = url.pathname === "/internal/crypto-arm" ? Math.max(30_000, CRYPTO_CADENCE_S * 1000) : interval;
  const phase = offset % cadence;
  const slot = Math.floor((now - phase) / cadence) * cadence + phase;
  const target = pending !== null && pending > now ? pending : (slot >= now ? slot : slot + cadence);
  await this.state.storage.setAlarm(target);
  return json({ desk_id: deskId, alarm_pending: pending !== null, target_ms: target, now_ms: now, offset_ms: offset, interval_ms: interval, next_in_ms: target - now });
}
```

If a desk already defines a no-op `alarm()` stub (some tracks have one to
comment against outbound streams), remove it before adding the cascade
handler — duplicate `alarm()` = TS2393 duplicate function implementation.

## The 11-step cycle (runCycleLocked, fixed order, never skipped)

Each step stamps `trace[phase] = new Date().toISOString()`; the checkpoint
carries `phase_times` so a missed phase is visible in D1/overseer.

1. TIME_CHECK — broker clock (`/v2/clock`), drift check; outside hours → halt.
2. PORTFOLIO_STATE — account/holdings/positions/orders snapshot.
3. BROKER_RECONCILIATION — fill cursor must be complete; else HALT, no trade.
4. DAILY_LOG_READ — `desk_daily_logs` row for today (institutional memory).
5. SCAN — Alpaca movers/screener first, Yahoo/TradingView as bounded fallback.
6. ANALYZE — technical stack per candidate + held position (see below).
7. DECIDE — one HOLD/NO_TRADE/BUY/SELL/ADD/EXIT per position.
8. EXECUTE — protected bracket (equity) or separate stop+target after fill (crypto).
9. LOG — `desk_decisions` row with technicals + broker confirmation.
10. DISTRIBUTE — sockets/overseer/Telegram (broadcast + throttled heartbeat + TG).
11. DAILY_LOG_UPDATE — append today's story to `desk_daily_logs`.

## Exit protocol (non-negotiable, every cycle, for every held symbol)

- Rank stop: position falls out of top-5 gainers → EXIT immediately (rank is the stop).
- Price floor: -10% from entry regardless of rank → EXIT.
- Volume death: relative volume < ~0.4x recent average → EXIT (no volume, no momentum).
- MACD bearish crossover → EXIT, no waiting for confirmation.
- Gravestone doji (long upper wick, tiny body) → EXIT on sight.
- Exhaustion combo: RSI > 70 + bearish MACD + red candle → EXIT.
- Re-entry only on confluence: volume spike + MACD bullish + catalyst/news +
  10-15% positive move held 2-3 cycles — no single signal is enough.

## Technical snapshot (analyze step)

`technicalSnapshot(symbol)` fetches Alpaca 5Min bars (40 bars, feed=sip) and
computes: relative volume (last bar / avg of prior 10 — **5x is the floor**),
MACD(12,26,9) state (bullish/bearish cross), RSI(14), candle signal
(doji_bearish / green_strength / red_strength / neutral), change_pct from
cycle-open. Reserve the `unavailable` state for any signal whose bars are
insufficient — never fabricate a technical.

## D1 tables (per-desk DB)

- `desk_scans`, `desk_trades`, `desk_events` — pre-existing.
- `desk_daily_logs (desk_id, day UNIQUE, entries, cycle_count, ...)` — the
  daily story; `loadDailyLog()` at step 4, `appendDailyLog()` at step 11 with
  an UPSERT (`ON CONFLICT(desk_id, day) DO UPDATE ... entries = excluded.entries`)
  appending the runtime JSON entry.
- `desk_decisions` — one row per decision: action, reasons, rank, price,
  change_pct, volume, relative_volume, macd_state, rsi, candle_signal,
  technicals, intent, broker_confirmation.

## Verification after deploy

```bash
# Each desk's DB in isolation (never a shared file):
env -u CLOUDFLARE_API_TOKEN wrangler d1 execute fib-alpaca-N-db --remote --command \
  "SELECT day, cycle_count, last_entry_ts FROM desk_daily_logs ORDER BY updated_at DESC LIMIT 3" --json
# cycle_count advancing every ~60s per desk = cascade live.
```

## Deployed state (re-verify before trusting anything above)

| Surface | Deployed value |
|---|---|
| `triggers.crons` | `* 13-20 * * 1-5` on all three desks (09:00–16:00 ET weekdays). No weekend crypto schedule is deployed |
| `CASCADE_OFFSET_MS` | a1=0, a2=20000, a3=40000 |
| `CASCADE_INTERVAL_MS` | 120000 (stock) |
| `CRYPTO_CADENCE_S` | 180 |
| `AGENT_SCHEDULE_ENABLED` | absent → `scheduled()` proceeds past it |
| `SERVER_PACKET_PUSH` | absent → `scheduled()` returns before arming, and `alarm()` returns unless it is exactly `"false"` |

Consequence: **a present cron is not a running cycle.** The cron is a
presence marker; the server's `packet.push` is what runs the desk. An unset
`SERVER_PACKET_PUSH` disables the self-arming path even though the repo source,
README and `wrangler.jsonc` look unchanged — confirm against the deployed bundle
(see SKILL.md).

DBs fib-alpaca-1/2/3-db; traces @5%; every desk's migration SQL lives in ITS OWN
`cloudflare/migrations/`.

## Pitfalls

- **`CASCADE_STAGGER_MS` must match the actual stagger in code** — if you change the env var but the worker code hardcodes a different stagger, alarms drift off the phase grid and desks can collide. Verify the env var matches the source.
- **A guard written `if (env.X !== "false") return;` disables the path when `X` is unset** — unset is not `"false"`, so the early return wins. Write failsafe guards as explicit equality against the ENABLING value (`=== "false"` to run the failsafe) and set the var explicitly in the deployed config; otherwise the behavior you read in the source is not the behavior that runs, and nothing logs an error because the return is silent by design.
- **Never claim a desk cycles because cron exists, or because cycles ran yesterday** — check the three surfaces together: the deployed `triggers.crons` + the deployed guard var (bundle read), the transport that carries `packet.push`, and the freshest desk event in `state/logs/daily/alpaca-N/`. Two of three agreeing is how a silent pipeline reads as healthy.
