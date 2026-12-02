# Premarket Session — 2026-06-07 (Sunday ~8 PM ET / 2026-06-08 00:xx UTC) — v2

**Cron run:** Scheduled `trading-bot-sunday-premarket` / `fast-peak-scanner-sunday` for Sunday 8 PM ET premarket

## Summary

- **Account state:** Portfolio $108,222 | Buying power $213,801 (daytrade) | 1 equity position (MRLN 1090 @ $9.18) + 6 crypto positions (AAVEUSD, AVAXUSD, DOGEUSD, ETHUSD, LINKUSD, PEPEUSD)
- **Scan results:** 2 qualified penny stock candidates (SMTK +84%, BGMS +162%) — both met v2.2 criteria; RMSG +196% had rel vol <10x threshold
- **Planned orders:** 2 limit buys at half-size starter (~$5.4K each) with sequential stops at -5% (to place at 9:30 AM ET)
- **Outcome:** **Zero orders placed** — Alpaca MCP server unreachable for entire session

## MCP Server Outage Details

### Error Pattern
```
Error calling tool 'X': HTTP error 400: Bad Request...
MCP server 'alpaca' is unreachable after 3/4 consecutive failures. Auto-retry available in ~Xs.
Do NOT retry this tool yet — use alternative approaches or ask the user to check the MCP server.
```

### Affected Tools (all failed)
1. `mcp_alpaca_get_stock_latest_quote` — 5 consecutive failures (parameter format → server unreachable)
2. `mcp_alpaca_get_stock_snapshot` — 1 failure (server unreachable)
3. `mcp_alpaca_place_stock_order` — 3 consecutive failures (parameter format → server unreachable)

### Behavior Observed
- First calls to `get_stock_latest_quote` returned HTTP 400 "Invalid format for parameter symbols: query parameter 'symbols' is required" (string params issue)
- Correcting to `symbols="RMSG,BGMS,STI,SMTK"` still failed
- Subsequent calls triggered "MCP server unreachable" with auto-retry countdown (~59s → ~56s → ~49s → ~40s)
- **No recovery within session window** — server remained down
- **All trading capability lost** for this cron cycle

### Comparison to Prior Outage (same day, ~11 PM ET run)
| Aspect | Prior Run (~11 PM ET) | This Run (~8 PM ET) |
|--------|----------------------|---------------------|
| Buying Power | $398,944 | $213,801 |
| Crypto Positions | 5 | 6 |
| Qualified Candidates | BGMS, SMTK, BESS | SMTK, BGMS |
| Auto-retry timer | ~59s → ~27s → ~9s | ~59s → ~40s (no recovery) |
| Server recovery | Recovered in prior session (2026-06-08 third run) | No recovery this session |

## Candidates Found (Missed Opportunity)

| Symbol | Price | Gap | Rel Vol | Category | Planned Qty | Limit | Stop (5%) |
|--------|-------|-----|---------|----------|-------------|-------|-----------|
| SMTK | ~$0.75 | +84% | ~28× | Penny | 7,000 | $0.78 | $0.74 |
| BGMS | ~$4.00 | +162% | ~15× | Penny | 1,300 | $4.00 | $3.80 |

**SMTK:** Penny stock ($0.40–$0.75 range), massive premarket volume 140M vs ~5M avg (28×), gap 84% → **BEST setup**
**BGMS:** Penny stock ($1.50–$4.00 range), volume 39M vs ~2.7M avg (15×), gap 162% → **Strong setup**
**RMSG:** +197% gap but rel vol ~3.9× (<10× penny threshold) → filtered out

Both SMTK and BGMS exceeded all penny criteria (gap >15%, rel vol ≥10×). Portfolio capacity: 3 slots available (<10 positions), 0/15 unique stocks today.

## Root Cause Hypotheses

1. **Idle MCP server cold-start** — Server fails initial requests after inactivity window
2. **Auth token expiry** — OAuth token refresh failure on first requests
3. **Container/network issue** — MCP server container unhealthy or restarting
4. **Rate limit reset window** — Token bucket empty at cron start time

## Lessons Reinforced

1. **MCP server reliability is a single point of failure** — Trading bot only as available as MCP connection
2. **Pre-flight health check必不可少** — Must call lightweight tool (`mcp_alpaca_get_account_info`) before scanning; if it fails, wait 30-60s and retry before proceeding
3. **Don't trust auto-retry countdown** — "Auto-retry available in ~Xs" is optimistic; actual recovery may require manual intervention
4. **Graceful degradation needed** — Log candidates to local file/queue; attempt orders on next cron run rather than abandoning
5. **String parameter requirement** — `qty` and `limit_price` MUST be strings in MCP tool calls, not numbers (validated via error messages)

## Recommended Mitigations (Architecture Level)

- Add local state persistence (candidate queue in `C:\Users\germi\AppData\Local\hermes\logs\premarket-candidates.json`)
- Implement health check + exponential backoff retry before order phase in scanner scripts
- Add alert/notification when MCP is down (user notification via send_message or cron output)
- Consider fallback: store orders locally and retry on next tick with `terminal` background API calls
- Add MCP server status check to cron wrapper scripts