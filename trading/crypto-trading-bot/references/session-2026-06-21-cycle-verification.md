# Session 2026-06-21 15-Minute Cycle Verification

## Cycle Execution Summary

**Timestamp:** ~20:30-20:35 UTC (cron cycle autonomous-crypto-tradebot-agent)

### Positions Retrieved (REST API)
- AAVEUSD: 27.1955 qty, entry $74.61, current $76.28, P&L +$45.33 (+2.2%)
- DOTUSD: 422.61 qty, entry $1.02, current $0.97, P&L -$19.64 (-4.6%)
- XRPUSD: 0.3528 qty, entry $1.14, current $1.14, P&L ~$0.00 (-0.1%)
- ALOT (equity): 5,224 qty, entry $28.36, current $28.57, P&L +$1,097.04 (+0.7%)

### Open Orders
- 39 total open orders
- Crypto scale-out orders active:
  - XRP: scaleout-xrp-30pct-1781794517 (qty=0.106 @ $1.254), scaleout-xrp-50pct-1781794517 (qty=0.176 @ $1.197)
  - AAVE: scaleout-aave-30pct-1750184001 (qty=8.16 @ $81.97), scaleout-aave-50pct-1750184003 (qty=13.6 @ $78.26)
  - DOT: scaleout-dot-30pct (qty=158.48 @ $1.117), scaleout-dot-50pct (qty=264.13 @ $1.066) ← **BUG**
- Equity stop order: stop-alot-1781794218 (qty=5,224 @ $26.93 stop)

### Scale-Out Validation (CRITICAL)
| Position | 50% Expected | 30% Expected | Actual 50% | Actual 30% | Status |
|----------|--------------|--------------|------------|------------|--------|
| AAVE (27.2) | 13.6 | 8.16 | 13.6 | 8.16 | ✅ CORRECT |
| DOT (422.61) | 211.31 | 126.78 | 264.13 | 158.48 | ❌ **BUG: Sum = 422.61 (100%, not 80%)** |
| XRP (0.353) | 0.1765 | 0.106 | 0.176 | 0.106 | ✅ CORRECT |

### MACD Analysis (MACD(6,13,5) on 1h bars)
| Symbol | Bars Available | Close | MACD | Histogram | Trend |
|--------|----------------|-------|------|-----------|-------|
| AAVE/USD | 50 | 62.96 | ~0.0 | -15.08 | Bearish |
| DOT/USD | 50 | 0.9668 | 0.0018 | -0.97 | Weak bullish |
| XRP/USD | 100 | 1.1535 | 0.0014 | -1.15 | Weak bullish |

### Cron Job Status (VERIFIED ACTIVE)
- `crypto-stop-monitor-1min`: ✅ EXISTS, schedule `*/1 * * * *`, last_status ok, 6,362 completed runs
- `autonomous-crypto-tradebot-agent`: Next run 20:00, last_status ok
- `crypto-trading-bot-scanner`: Next run 19:55, last_status ok

### CoinGecko Scanner Results
- Movers (>3% 1h): UB (+55.94%), LAB (+20.74%), EIGEN (+13.49%), 2Z (+10.12%), TRUMP (+7.29%)
- **None actionable**: All top movers are microcap coins NOT available on Alpaca

### Key Findings
1. **DOT scale-out qty BUG CONFIRMED**: Orders sum to 100% instead of 80%
2. **Scale-out protection compromised** for DOT position
3. **Position capacity:** 3/3 crypto positions - at maximum
4. **Quiet market**: Volume ratios all < 1.5x across positions
5. **ALOT equity stop active** at $26.93 (8.8% below entry)

### Action Required
- **CANCEL both DOT scale-out orders immediately**
- **REPLACE with correct quantities**: 211.31 (50%) + 126.78 (30%)
- Use timestamp-based client_order_id to prevent duplicate ID errors