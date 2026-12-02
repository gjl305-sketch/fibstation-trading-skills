# Worker storage budget + packet contract

Depth for the SKILL.md rules: DO row-quota failure mode, the memory/mirror helper pattern, the server→worker packet contract, and live-verification probes.

## DO storage quota failure mode

- Free-tier Durable Objects SQLite storage has row-read/row-write quotas ("Exceeded allowed rows read in Durable Objects free tier" on any storage op).
- Burn drivers: per-cycle checkpoint/snapshot rewrites (big JSON = many rows each) and steady snapshot polling (5-key reads at 10s cadence ≈ 43k rows/day).
- When exhausted EVERY storage op throws — snapshot/status endpoints 503 with `desk_request_failed` and the request wrapper opens a 60s circuit breaker.

## Helper pattern (sg/sp/sgMulti/spAll)

- `memStore` Map first; storage second; on quota error latch `storageDegraded` (per DO instance) and fall back to D1 `desk_state_mirror` for durable keys; if `storageDegraded` is latched, writes go to memory + mirror, reads come from memory → mirror.
- `LOCAL_ONLY_STATE_KEYS` set (checkpoint, latest_snapshot, cycle_decisions, market_watchlist, watchlist, recent_trades, last_station_update, reconciliation_cursor): sg/sp return/skip BEFORE any storage call — these keys never touch DO or D1; the station receives them as WS envelopes instead.
- Snapshot/status handlers return `source: "d1_mirror_or_memory"` + `storage_degraded: true` rather than 503ing.
- `state.storage.get(string[])` returns `Map<string, unknown>` — preserve that type through helpers (Record's index signature makes `.get` resolve to unknown → TS18046 at every call site).
- `desk_state_mirror` migration: `CREATE TABLE IF NOT EXISTS desk_state_mirror (desk_id, state_key, value, updated_at, PRIMARY KEY(desk_id, state_key))` — one table per desk DB, 003_*.sql.
- Known ceiling: `storageDegraded` latch does not self-clear; add a periodic probe (one storage read attempt) if you want DO storage to resume after the daily quota reset.

## EOD batching (worker side)

- Daily log = memory buffer + `daily_log.entry` WS push per cycle ({channel, day, data:{at, cycle_id, session, actions, executed, positions, equity, reason}}). Buffer cap ~1440 (one day); day rollover just resets.
- No D1 write anywhere in the worker (no CLOSED flush, no eod-flush route) — the overseer owns the ONE batched D1 `desk_daily_logs` write per desk per day, sourced from the local MD/jsonl.
- `loadDailyLog` reads D1 once per day (day-cached) — D1 daily-log reads/writes are 1/day, not 1/cycle.
- desk_decisions / desk_scans per-cycle INSERTs removed; decisions stream via WS (`market.decisions`, `station.cycle`). Remaining event-driven D1 writes: desk_trades + desk_events (~tens/day, order lifecycle + protection anomalies).

## Rate limiting

- wrangler.jsonc: `"ratelimits": [{"name": "DESK_RATE_LIMIT", "namespace_id": "3001"|"3002"|"3003", "simple": {"limit": 24, "period": 60}}]` — namespace_id is unique PER DESK on the account (shared namespace = shared counters across desks).
- Code: `env.DESK_RATE_LIMIT.limit({ key: pathname })` for /internal/snapshot, /client/account-events, /internal/intent, /internal/cycle; 429 `{error:"rate_limit_exceeded"}` on `!success`. Does NOT crash if the binding is absent.
- Behavior: per-location, eventually consistent — short bursts pass before counters catch up; the in-process per-IP edge limiter (snapshot 10s) will 429 before the binding does for single-IP tests.
- Deploy output prints the binding, e.g. `env.DESK_RATE_LIMIT (24 requests/60s) Rate Limit` — grep deploy output to confirm the binding actually deployed.

## Packet contract (server → worker)

- Transport: server→worker over the existing bridge WS (worker `webSocketMessage`/`handleClientMessage`); CF workers cannot reach 127.0.0.1, so push, never pull. The station's AgentLink kind allowlist (`scripts/bridge/advisory/agent_link.py`) must include new envelope kinds (it currently accepts account.*, market.*, station.*, execution.lifecycle, ledger.snapshot).
- Content per desk: clock/date, account snapshot (no second broker snapshot by the worker), watchlist/scan (top moves), recent activity, news/catalyst, fibonacci + pattern + market-breadth enrichments, hermes-research per-account AI insights.
- Timing: packet materialized BEFORE the desk's T0. Worker cadence: cron `* * * * *` (crypto weekend arming detected in-code Sat/Sun ET), alarm re-arm 60s stocks / 45s crypto, cascade offsets a1=0 / a2=40000 / a3=80000.
- Symbol mapping: packet carries desk-canonical symbols (BTCUSD); the shared Alpaca crypto socket delivers BTC/USD — server maps stream→packet symbol.

## Live verification probes

- `wrangler versions list` can lag behind real deploys — verify with endpoint behavior instead:
  1. `/internal/snapshot` returns 200 with `storage_degraded` (new code) vs 503 `desk_request_failed` (old).
  2. `/internal/eod-flush` unauthorized → 401, authorized → 200 (route existence = new code).
  3. D1 row freeze: `SELECT count(*) FROM desk_decisions WHERE ts >= <redeploy>` stays flat across a 60s window while cycles keep running.
- Deploy auth: `env -u CLOUDFLARE_API_TOKEN wrangler deploy` (OAuth in ~/.wrangler/config/default.toml; a stale CLOUDFLARE_API_TOKEN env var otherwise fails with Invalid access token 9109).
- Desk broker keys: a1 `ALPACA_API_KEY`/`ALPACA_SECRET_KEY`, a2 `ALPACA_LIVE_DATA_API_KEY`/`_SECRET_KEY` in the working .env; a3 keys exist ONLY as write-only wrangler secrets — no local pull possible, use D1/WS evidence for that desk.
- Two trees: deploy from the working tree that has node_modules (`Desktop/trading-system-overhaul-2026-07-23/desks/<id>/cloudflare/`); `Desktop/fib-station-code/...` is the code-only mirror — copy index.ts + wrangler.jsonc + migrations over after each change.
