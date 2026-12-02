# Fib Streams: Tradier → alpaca-2 + Dynamic Rank/Time/AV

Pointer for Fib Station maintainers. Full broker cutover detail:  
`trading-pitfalls/references/tradier-removed-alpaca2-2026-07-31.md`  
Verification discipline:  
`trading-pitfalls/references/implemented-means-curl-2026-07-31.md`

## Streams status contract (after 2026-07-31)

Expected `/api/streams/status` keys:

```
alpaca:market | alpaca:account
moomoo:market | moomoo:account
alpaca-2:market | alpaca-2:account
```

**No `tradier:*`.** If Tradier appears, running PID is stale — kill 5000 and relaunch from `trading-system-overhaul-2026-07-23`.

## Canonical data routes added same session

| Route | Purpose |
|-------|---------|
| `GET /api/time` | UTC + CT + ET + `market_session_et` (mcp-server-time substitute) |
| `GET /api/hermes/time` | alias |
| `GET /api/hermes/pre-market-rank?limit=N` | dynamic toppers: scanner → AV → cache |
| `GET /api/hermes/alphavantage` | AV REST proxy |
| `GET /api/hermes/alphavantage/verify` | rank vs AV cross-check |

## Dynamic stream sync

- `_sync_scanner_to_stream()` + 60s loop
- Resolves symbols via `get_pre_market_rank` / scanner (no hardcoded megacaps)
- Subscribes: Alpaca market, Moomoo market, **alpaca-2** market
- Cap symbols if IEX reports `symbol limit exceeded` (drop warrants `*W`, keep top 10–15)

## Desk HTML / kill-restart

- Always `python -B`; clear `__pycache__` after server edits
- Kill with PowerShell `Stop-Process`, not MSYS `taskkill /F`
- Confirm one LISTEN on 5000 before claiming restart ok
