# UI Component Review — Dashboard (2026-09-06)

Full review of every component/toggle at http://127.0.0.1:5000/. Found + fixed 9 real bugs; committed 94ba7a35.

## Root cause pattern: half-migrated endpoints

On Sep 1 the server closed the `/api/hermes/*` namespace (commit 4a336b3) and the frontend `api()` wrapper returns `{state:'unavailable', code:'not_exposed_by_worker_or_server'}` for those paths BY DESIGN. But some public market endpoints were restored server-side and the frontend was never repointed:

- `/api/market/movers` (restored in e6cafbb) — frontend still called `/api/hermes/movers` → UNAVAILABLE
- `/api/market/crypto-movers` — same
- `_validated_quotes_payload()` defined but NEVER ROUTED — wire `/api/market/quotes`
- `_ladder_payload()` defined but NEVER ROUTED — wire `/api/market/ladder`

## The 9 fixes
1. **CRITICAL crash**: `mkMv` in renderVals did `m.rvol.toFixed(1)` — Yahoo public screener returns `rvol: null` for every row. Also `change` always prefixed '+'. Error: `Root.renderVals(): Cannot read properties of null (reading 'toFixed')` at page top. Fix: null-guard rvol (`'—'`, bar 0, no VOL SURGE), sign-aware change/chStyle.
2. loadMovers → `/api/market/movers?top=10` (shape identical: movers[] + losers[]).
3. loadCryptoMovers → `/api/market/crypto-movers?top=5` AND **it was missing from the poll schedule entirely** (`poll(() => this.loadCryptoMovers(), 60000, 500)` added).
4. loadQuotes → `/api/market/quotes?symbols=` + server route (returns `quotes` + `catalysts`; quote book is stream-fed so per-symbol `state:'unavailable'` is honest until worker market events arrive).
5. loadLadders → `/api/market/ladder?agentId=` + server route (returns provenance `worker_owned_l2`/`l1_only` + note).
6-9. Verified OK (not bugs): WS/TG toggles, engine toggle, all chart types (only render in φ ENGINE mode — by design), legacy 404s (by design), Overseer NO ACCOUNT SNAPSHOT (orchestrator has no broker account — by design).

## How to check a dashboard feature quickly
1. Hook console: `console.error` + `unhandledrejection` → window.__errHook.
2. Click every control by text; verify STATE CHANGE, not just no-error.
3. Fetch the endpoints independently (curl) to split UI vs API issues.
4. If a server function exists but no route: grep `path == "/api/..."` branches — an un-wired helper is the easy fix.
5. After repointing an endpoint, verify the poller still exists in the `poll(() => ...)` block.
6. Ticket-flow test without placing orders: stub confirm (`var oc = window.confirm; window.confirm = m => { window.__confirmMsg = m; return false; }`) — use `var`, not `const`, across js() calls.

## Remaining legacy (by design, await replacement)
22 `/api/hermes/*` calls remain blocked: news, congress, insiders, legends, world, backtest/*, llm/models, agent-config, options/*, order, liquidate, trade-history, trade-technicals, market/providers, portfolio/gainers, streams/restart, alpaca/news. These panels show UNAVAILABLE until Worker/server contracts replace them. SELL buttons + submitTicket are Worker-owned guards (correct).
