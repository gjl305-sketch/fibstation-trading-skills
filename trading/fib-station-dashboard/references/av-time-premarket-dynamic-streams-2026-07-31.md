# Alpha Vantage + Time + Premarket Rank + Dynamic Streams (2026-07-31)

## User signal
- "would it be better to also host it inside the fib server like the others?" → **yes, host in Fib Station**
- "why is none of this implemented" → earlier session claimed success while CF 404'd, `/api/time` missing, streams hardcoded

## Failure modes that looked like "done"
| Claim | Actual |
|-------|--------|
| Premarket rank on moomoo CF worker | `getPreMarketRank` was **outside** the class; `main` is `moomoo-think-agent.ts` with no `/api/pre-market-rank` → HTTP "Not found" |
| MCP time loaded | `mcp-server-time` config entry only; import fails (`McpError` from mcp SDK mismatch) |
| `/api/time` | Nested inside hermes route branch → bare `/api/time` 404 |
| Moomoo stream dynamic | Default seed `SPY,QQQ,AAPL,TSLA`; only Alpaca `_sync_scanner_to_stream` existed |
| AV verify | Scanner returned decisionslog `top_5` shape → empty `matches` |

## Working design (canonical tree)
`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23`

### Bridge (`hermes-bridge.py`)
- `alphavantage_query(function, symbol=None)` — REST to alphavantage.co with `ALPHA_VANTAGE_API_KEY`
- `get_time_snapshot(tz=None)` — UTC/CT/ET + `market_session_et`
- `get_scanner_results()` — normalized gainers with multi-source fallback + last-good cache
- `get_pre_market_rank(limit=20)` — dynamic rank; caches `logs/last_premarket_rank.json`

### Server (`scripts/windows_fib_station_server.py`)
- Top-level: `/api/time`, `/api/hermes/time`
- Hermes: `/api/hermes/alphavantage`, `/verify`, `/pre-market-rank`
- Moomoo adapter: **no** hardcoded mega-cap default
- `_sync_scanner_to_stream` + 60s loop updates **Alpaca and Moomoo** subscriptions from rank

### CF worker (`cloudflare/moomoo-agent`)
- Route on `moomoo-think-agent.ts` default export fetch:
  - `/api/pre-market-rank` (tries Fib Station, then AV; empty+note if AV rate-limits)
  - `/api/time`
- Never leave orphaned `@callable` methods after class closing `}`
- `wrangler.jsonc` `main` must match the file that owns HTTP routes (`moomoo-think-agent.ts`)

## Verify curls (must all succeed before saying done)
```bash
curl -s http://127.0.0.1:5000/api/time
curl -s "http://127.0.0.1:5000/api/hermes/pre-market-rank?limit=5"
curl -s "http://127.0.0.1:5000/api/hermes/alphavantage/verify"
curl -s http://127.0.0.1:5000/api/streams/status
curl -s https://moomoo-agent.gjl305.workers.dev/api/time
curl -s https://moomoo-agent.gjl305.workers.dev/api/pre-market-rank
```

## Prefer Fib Station over MCP for trading data
Scalpers and crons should call `http://127.0.0.1:5000/api/...` directly. Separate MCP processes add restart surface and auth path the bots don't use.