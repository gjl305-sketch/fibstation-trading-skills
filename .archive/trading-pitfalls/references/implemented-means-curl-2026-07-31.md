# "Implemented" Means Live Curl (2026-07-31)

User signal: **"why is none of this implemented"** after summary tables claimed AV/time/premarket/CF/stream work.

## What looked done but wasn't
| Claim | Actual |
|-------|--------|
| CF `/api/pre-market-rank` | wrangler `main` ≠ edited file; orphan `@callable` outside class; no HTTP route → plain `Not found` |
| MCP time | config only; `mcp-server-time` import broken (`McpError`) |
| `/api/time` | nested under hermes elif → bare path 404 |
| Moomoo stream dynamic | hardcoded SPY/QQQ/AAPL/TSLA seed; Alpaca-only scanner sync |
| AV verify | left side empty decision_log shape → `matches: []` |

## Rule
Do not report DONE from code existence or `wrangler deploy` alone. Prove:

```bash
curl -s http://127.0.0.1:5000/api/time
curl -s "http://127.0.0.1:5000/api/hermes/pre-market-rank?limit=5"
curl -s "http://127.0.0.1:5000/api/hermes/alphavantage/verify"
curl -s http://127.0.0.1:5000/api/streams/status
curl -s https://moomoo-agent.gjl305.workers.dev/api/pre-market-rank  # not plain Not found
```

## Prefer Fib Station over trading MCP
AV + time + premarket rank belong on Fib REST (`/api/hermes/*`, `/api/time`). Scalpers call localhost:5000 directly.

## Related
- `fib-station-dashboard/references/av-time-premarket-dynamic-streams-2026-07-31.md`
- `multi-broker-streaming/references/dynamic-rank-stream-sync-2026-07-31.md`