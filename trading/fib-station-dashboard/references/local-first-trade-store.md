# Local-first trade store + TradingView card charts (2026-09-08)

## Data path (the contract)
- Timeline + card TRACK tab: UI `loadTimeline()` fetches
  `/api/data/trade-history?broker=&start=` and `/api/data/portfolio/gainers?n=3&broker=`.
- NEVER call `/api/hermes/*` — the server 404s the whole namespace on purpose
  ("Hermes is a separate local agent boundary"), and the UI `api()` helper also
  blocks paths containing `/hermes/` (returns `unavailable`).
- Both new routes are gated like desk-events: `_has_local_session()` OR
  `X-Fib-Advisory-Token` (FIB_ADVISORY_LOCAL_TOKEN in .env).

## Server store: scripts/local_trade_store.py
- Persists fills from worker events (`worker_desk_events.jsonl` records,
  `data.fills` array) to `state/trade_log/local_fills.jsonl`, deduped by
  broker+activity id (`_key = broker::id`). Idempotent backfill from the event
  log on startup.
- Broker supplement: `merge_broker_fills()` reuses `trade_history._fetch_alpaca_fills`
  (per-account AlpacaAdapter, cached 600s) and appends missing broker fills;
  writes `state/trade_log/verification.json` per broker
  `{local, broker_count, added, missing, verified, gaps, fetched_at}`.
- Background triggers: `_broker_supplement_all()` once on first store access;
  `_maybe_broker_supplement(broker)` stale-while-revalidate (10min) on request.
- `round_trips()` = FIFO pair_fills over local fills + open positions; sources
  `local-log` / `local-log+broker-verified`; `top_gainers_and_last()` feeds the
  TOP-3-GAINERS + LAST-TRADED chips and the chart symbol picker.

## UI (index.html)
- Agent cards default `chartSrc: 'tv'` (TradingView advanced-chart widget,
  `mountAgentTV(el, sym)` — clone of the working rail-widget pattern; the
  widget loads its own data, so no broker stream is needed).
- After each timeline poll, each desk agent's `sym` is set to its last traded
  ticker or crypto (from gainers.last), so the card chart always has a
  meaningful symbol.
- `tlSourceLabel` maps `local-log+broker-verified` → LOCAL+VERIFIED,
  `local-log` → LOCAL.

## Pitfalls learned
- Duplicate server instances (`.venv\Scripts\pythonw.exe` AND uv pythonw both
  running windows_fib_station_server.py) fight over port 5000 → crash-loop.
  Detect: `wmic process where "name like '%python%'" get ProcessId,CommandLine
  /format:list`; keep the one crash_recovery launches. Kill with
  `taskkill.exe /F /PID <pid>` (double-slash //F fails; `cmd //c "..."` opens
  a banner prompt and does NOT run the command).
- The worker snapshot `fills` array is a rolling recent-window (overlapping),
  so dedupe by id is mandatory; broker history supplies full coverage.
- alpaca-3 has no server-side broker keys (worker owns creds, write-only) —
  open-positions for it reports a gap; timeline still shows its local fills.
