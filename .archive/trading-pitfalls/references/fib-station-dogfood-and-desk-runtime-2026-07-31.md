# Fib Station dogfood + desk runtime — 2026-07-31

Companion to `fib-station-dashboard/references/dogfood-findings-2026-07-31.md`.

## Pitfalls to remember

### 1. Alpaca market stream "live" but dead
- `state=live`, `degraded_reason=symbol limit exceeded`, `last_event_at=null`
- Cap symbols; strip warrants `*W`; honor blocklist (NUWE, …)
- Do not trust readiness/`STREAM` UI from state alone

### 2. File on disk ≠ served
- `alpaca-desk.html`, `a2ui-bridge.html` existed → 404 Static file not public
- Fix public frozenset alongside `moomoo-desk.html`

### 3. Money GETs open / mutations guarded
- GET account/positions/trades/moomoo 200 no auth (even Origin evil.com)
- POST order → 403 local_session_required (correct)
- Risk if ever bound off 127.0.0.1 — gate GETs or refuse non-loopback

### 4. UI $0 while API has equity
- Overseer forced balance 0 is intentional
- hermes-trading $0 when `/api/hermes/account` has equity = hydrate/`Promise.all`/empty-catch bug
- movers/stats timeouts feed "AWAITING MOVERS FEED"

### 5. Tradier still in supervisor
- User: Tradier fully removed
- Remaining 401 market stream → diagnostics overall_state=error

### 6. Subagent ≠ durable trade desk
- `delegate_task` = short monitor/setup only (dies with parent)
- Durable = hermes-trading / moomoo / CF harness POST + crons
- Fib Station = operator glass

### 7. Dogfood tool notes (Windows)
- Prefer Python urllib batch probes under `./dogfood-output/api/`
- browser_vision may fail; keep `screenshot_path` as MEDIA evidence
- Do not stall dogfood on vision provider errors
