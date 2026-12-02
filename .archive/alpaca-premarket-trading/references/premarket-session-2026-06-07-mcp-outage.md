# Premarket Session — 2026-06-07 (Sunday 8 PM ET intended / Monday ~12:05 AM ET actual)

## Context
- **Cron trigger**: Sunday 8 PM ET "premarket starts" (user-specified)
- **Actual execution**: Monday ~12:05 AM ET (~4 hours after intended)
- **Alpaca clock**: Market CLOSED, `next_open` = Monday 9:30 AM ET (regular), premarket = 8:00 AM ET Monday–Friday
- **Finding**: **No Sunday 8 PM ET session exists on Alpaca**. Cron running at intended time would find zero live data.

## Scanner Results (TradingView Gappers)
| Symbol | Price | Gap% | PreMkt Vol | Category | Meets Criteria |
|--------|-------|------|------------|----------|----------------|
| RMSG   | $3.27 | +45.45% | 77.73M | Penny ($0.10–$5) | ✅ gap>15%, massive vol |
| BGMS   | $2.72 | +159.43% | 33.81M | Penny | ✅ gap>15%, massive vol |
| SMTK   | $0.59 | +27.56% | 134.99M | Penny | ✅ gap>15%, massive vol |
| MRLN   | $9.18 | +46.24% | 5.44M | Small cap (held) | ✅ re-entry exempt |

## Portfolio State
- Equity: $108,222 | Buying Power: $213,801 | 1 open equity position (MRLN)
- Unique stocks today: 0 | Penny losses: 0 | Well under all limits

## Blocker: MCP Server Unreachable
**Timeline:**
1. `mcp_alpaca_get_all_positions` ✅ success
2. `mcp_alpaca_get_account_info` ✅ success  
3. `mcp_alpaca_get_asset` ×6 → 404 for SMTK/DEVS/BCDA/BGMS/BESS/MRLN
4. `mcp_alpaca_place_stock_order` ×3 → "MCP server 'alpaca' unreachable after 4 consecutive failures. Auto-retry available in ~56s."

**Impact:** All trading tools (quotes, assets, orders, account) failed simultaneously. No orders placed. 4 qualified candidates missed.

**Root cause pattern:** MCP server fails after idle period, brief retry window (~30-60s) may not auto-recover. Server returned "unreachable after 3 consecutive failures" with countdown timer that may not actually restore connectivity.

## Mitigation Strategies
1. **Pre-flight health check**: Before scanning, call lightweight endpoint (e.g., `get_account_info`) to verify MCP responsiveness
2. **Graceful degradation**: If MCP unreachable, queue qualified candidates to JSON file, retry on next cron cycle (5-min intervals)
3. **Exponential backoff**: Wait 30s + jitter before retrying failed MCP calls
4. **Circuit breaker**: After 3 consecutive full-outage cycles, alert and pause trading

## Key Learnings
- **Browser extraction works**: `browser_console` on TradingView Gappers table returned 20+ rows instantly — reliable scanner backup when MCP fails
- **Re-entries exempt**: MRLN (held from prior session) doesn't count toward 15 unique stocks/day cap
- **Cron timing mismatch**: User's "Sunday 8 PM ET" mental model ≠ Alpaca reality (8:00 AM ET Monday–Friday). Fix: Schedule cron for **8:05 AM ET Monday** for true first-push capture
- **Parameter string requirement confirmed**: `qty` and `limit_price` must be strings (`"500"`, `"9.20"`)