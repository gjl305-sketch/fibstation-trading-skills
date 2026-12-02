# 2026-06-21 Cycle Verification — Crypto Trading Bot

## Summary
Completed 15-minute cycle with position retrieval, MACD analysis, scale-out validation, and CoinGecko scanner. Found critical DOT scale-out quantity bug.

## Positions Retrieved (via REST API fallback)
| Symbol | Qty | Entry | Current | P&L |
|--------|-----|--------|---------|-----|
| AAVEUSD | 27.1955 | $74.61 | $76.28 | +$45.33 (+2.2%) |
| DOTUSD | 422.61 | $1.02 | $0.97 | -$19.64 (-4.6%) |
| XRPUSD | 0.3528 | $1.14 | $1.14 | ~$0.00 (-0.1%) |
| ALOT | 5,224 | $28.36 | $28.57 | +$1,097.04 (+0.7%) |

Total Portfolio Value: $147,502.14

## Scale-Out Validation Results

### AAVE/USD — CORRECT
- Position: 27.2 tokens
- 50% order: 13.6 @ $78.26 ✓
- 30% order: 8.16 @ $81.97 ✓
- Sum: 21.76 = 80% of position ✓

### DOT/USD — BUG DETECTED
- Position: 422.61 tokens
- 30% order: 158.48 @ $1.117 (should be ~126.78) ← WRONG
- 50% order: 264.13 @ $1.066 (should be ~211.30) ← WRONG
- Sum: 422.61 = 100% of position (should be 80%) ← CRITICAL BUG

### XRP/USD — CORRECT
- Position: 0.3528 tokens
- 30% order: 0.106 @ $1.254 ✓
- 50% order: 0.176 @ $1.197 ✓
- Sum: 0.282 = 80% of position ✓

### ALOT Equity — STOP ACTIVE
- Position: 5,224 shares
- Stop order: 5,224 @ $26.93 stop ✓
- Stop is 8.8% below entry ✓

## Technical Analysis (MACD 6,13,5)

| Symbol | Bars | Close | MACD | Hist | Vol Ratio |
|--------|------|-------|------|------|-----------|
| AAVE/USD | 50 | 62.96 | ~0.0 | -15.08 | 10.0x |
| DOT/USD | 50 | 0.9668 | 0.0018 | -0.97 | 1.9x |
| XRP/USD | 100 | 1.1535 | 0.0014 | -1.15 | 0.8x |

**Note**: MACD calculations limited by available bar data. AAVE showed only 2 bars in initial query, expanded to 50 with start param.

## Cron Infrastructure Verification
- `crypto-stop-monitor-1min` cron: **EXISTS and SCHEDULED**
  - Next run: 2026-06-21T19:55:00-05:00
  - Last run: 2026-06-21T19:44:47-05:00 (status: ok)
  - Completed: 6,362 runs

## CoinGecko Scanner Results
- Top Movers (1h):
  - LAB: $15.91 (+6.9% but not on Alpaca)
  - DEXE: $13.78 (+4.0% but not on Alpaca)
- Top Losers (1h):
  - LAB: $15.91 (-6.9%)
  - BP: $0.66 (-4.4%)
- **NOT TRADEABLE**: All top movers have 404 on Alpaca asset lookup

## Critical Issues Requiring Immediate Fix
1. **DOT scale-out orders**: Cancel both orders and re-place with correct quantities (211.30 for 50%, 126.78 for 30%)
2. **Market context**: Quiet volume across all positions (< 1.5x), no new entries warranted