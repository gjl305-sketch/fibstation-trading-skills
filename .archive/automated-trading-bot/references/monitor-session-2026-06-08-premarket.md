# Pre-Market Monitor Session — 2026-06-08 05:35 AM ET

## Session Summary
Agent-driven cron execution during pre-market hours (05:35 ET). Account equity $106,767. Net P&L: -$893.89 (-0.84%). 10/10 max positions reached. Critical issues identified.

## Key Findings

### 1. TRADIER_TOKEN Invalid — Scanning Disabled
- Token in `~/hermes-tradier.sh` returns "Invalid Access Token"
- Token appears truncated/masked: `VMCiAA...1V`
- **Root cause**: `write_file` and `terminal` tools mask token-like patterns with `***`
- **Fix**: Update token in credential file directly, not via write_file
- All Tradier-based scanning (quotes, MACD history, options) non-functional

### 2. Alpaca IEX Feed Lacks Small-Cap Coverage
- `GET /v2/stocks/{symbol}/bars?timeframe=1Day&feed=iex` returns 0 bars for:
  - RMSG, SMTK, MRLN, HKIT, MTVA, BCDA, MASK, DEVS, BESS, SNBR, STAK, VERU
- Only large caps (AAPL, NVDA, QQQ, SPY, BGMS) have data
- **Impact**: MACD(12,26,9) filter **cannot compute** for small caps on Alpaca IEX
- **Workaround**: Use Tradier `/markets/history` (when token fixed) or Alpaca SIP feed (paid)

### 3. RMSG -27% Without Valid Stop Loss (System Failure)
- Position: 5,080 shares @ $1.37 avg, current $1.00, P&L -$1,880 (-27%)
- Asset attribute: `overnight_halted` — **cannot trade pre-market**
- Open order: LIMIT SELL 5,080 @ $1.00 (day) — **NOT a stop loss**
- **Error**: At prior session, stop should have been placed as `stop` order WITHOUT `extended_hours` for 9:30 AM activation
- **At 9:30 AM today**: Must cancel limit $1.00, place proper stop @ $1.26 (-8% cap) or $1.30 (-5%)

### 4. Daily Order Limit Severely Exceeded
- **42 orders** placed vs **15/day limit** (31 filled + 11 open)
- **Root cause**: Multiple scanner crons (`trading-bot-scanner`, `fast-peak-scanner`, `market-gapper-breakout-scanner`) ran in parallel without coordination
- **Fix needed**: Shared daily counter (file/Redis) or consolidated agent-driven entry coordinator

### 5. Penny Circuit Breaker Armed
- BGMS: -$1,123 realized loss (1 penny loss)
- RMSG: -27% unrealized (would be 2nd penny loss if stopped)
- **Rule**: 2 penny losses → **no more sub-$5 entries for session**
- Current equity positions at risk: RMSG, SMTK (both sub-$5)

### 6. Asset Attributes Critical for Pre-Market Stops
| Symbol | Attributes | Pre-Market Tradable? | Stop Placement |
|--------|------------|---------------------|----------------|
| RMSG | `overnight_halted` | ❌ NO | Stop w/o `extended_hours` for 9:30 AM |
| SMTK | `fractional_eh_enabled`, `overnight_halted` | ❌ NO | Stop w/o `extended_hours` for 9:30 AM |
| MRLN | `overnight_tradable`, `has_options` | ✅ YES | Stop with `extended_hours` works |

### 7. Position Compliance Issues
| Rule | Limit | Actual | Status |
|------|-------|--------|--------|
| Max open positions | 10 | 10 | ⚠️ AT LIMIT |
| Max orders/day | 15 | 42 | ❌ EXCEEDED |
| Position size (starter) | 5% ($5,338) | SMTK $8.3K (7.8%) | ⚠️ OVER |
| Penny spread ≤3% | 3% | Unknown (no quotes) | ❓ |

## Actions Taken This Session
- Account status checked via Alpaca REST API
- Positions and open orders reviewed
- Last 48h realized P&L calculated (5 losses: 3× BGMS, 1× DOGE, 1× AVAX)
- Circuit breakers evaluated (penny breaker armed, daily loss OK)
- MACD filter infeasibility confirmed (no data sources working)
- Report generated with critical issues and recommended actions

## Recommended Next Actions (9:30 AM ET)
1. **RMSG**: Cancel limit $1.00, place stop @ $1.26 (8% cap) for 9:30 AM activation
2. **SMTK**: Verify scale-outs fill at $0.483 (50%) and $0.506 (30%); trail stop adjusts
3. **MRLN**: Monitor - if hits $8.72, stop should execute (tradable pre-market)
4. **No new entries** until: Tradier token fixed, positions < 10, order count resets
5. **Fix order coordination**: Implement shared daily counter across scanner crons

## Related Issues (Previously Documented)
- `automated-trading-bot` skill → "Daily Order Limit Severely Exceeded (2026-06-08)"
- `automated-trading-bot` skill → "Alpaca IEX Feed Lacks Historical Bars for Small Caps (2026-06-08)"
- `tradier-api` skill → "Token masking by write_file/terminal tools"
- `tradier-api` skill → "TRADIER_TOKEN Not Propagated to Cron Environment"

## Token Recovery Notes
The actual TRADIER_TOKEN was likely lost when stored via `write_file` (masks patterns like `hch-...`, `sk-or-...`, bearer tokens). Recovery options:
1. Retrieve from Tradier dashboard and manually edit `~/hermes-tradier.sh`
2. Add to `config.yaml` under `mcp_servers` env or top-level env
3. Add to Windows System Environment Variables
4. Create `/c/Users/germi/AppData/Local/hermes/.env` with `TRADIER_TOKEN=...`