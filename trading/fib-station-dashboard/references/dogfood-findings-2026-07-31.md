# Fib Station Dogfood — 2026-07-31

Target: `http://127.0.0.1:5000/`  
Full human report: project `dogfood-output/report.md` (17 issues).

## Confirmed API (healthy bodies)

- Alpaca account/positions/trades — real equity and CYCU size
- Moomoo SIMULATE account — total_assets high six figures, acc_id present
- Mutations (order/cancel/options/sentiment) — 403 `local_session_required` ✅
- Copilot POST — 403 CSRF when tested without token ✅
- Static: `support.js` / `image-slot.js` 200; `moomoo-desk.html` 200

## Confirmed broken / degraded

| Item | Detail |
|------|--------|
| Money GETs unauthenticated | account, positions, moomoo account, trades, decision-log, diagnostics — 200 with Origin evil.com |
| alpaca:market | live + symbol limit exceeded + last_event null; ~22 symbols incl warrants |
| moomoo:market | multi-hour stale / flaky after RTH close |
| tradier:market | 401; agent still in diagnostics (policy: removed) |
| overall diagnostics | error; only hermes-trading ready=true at probe |
| UI KPIs | $0 / STREAM STARTING while API has money; overseer balance 0 by design |
| alpaca-desk.html | on disk, not public → 404 |
| a2ui-bridge.html | on disk → 404; index still references ag-ui/copilot paths |
| /api/hermes/movers, /stats | intermittent timeout |
| `<title>` | `{{ pb.tip }}` unrendered |
| Headers | no CSP / X-Frame-Options / X-Content-Type-Options |
| Moomoo desk a11y | headings only at first paint (thin shell / slow bind) |

## Hydrate map (index.html loadAgents)

- `hermes-trading.balance ← account.equity` when `alpacaOk`
- `moomoo.balance ← moomooAcct.total_assets`
- `default.balance ← 0` on purpose
- Status Active also needs `gatewayRunning` from agents payload
- Empty catch patterns hide partial failures

## Subagent answer (product)

Durable run: crons + harness profiles, not `delegate_task`.  
Leaf subagent OK for monitor/report only.

## Fix order

1. Auth or bound-scope money GETs  
2. Symbol cap + warrant/blocklist filter on Alpaca market stream  
3. Moomoo market reconnect  
4. Drop Tradier supervisor sockets  
5. Public static: alpaca-desk + a2ui-bridge  
6. loadAgents preserve last-good + no silent catch  
7. movers/stats timeouts  
8. title + security headers  
