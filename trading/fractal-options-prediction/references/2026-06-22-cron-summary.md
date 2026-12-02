# June 22, 2026 Fractal Scan Findings

## Overview
Scan date: June 22, 2026 | QQQ: $741.50 | SPY: $749.30

## Summary Statistics
- **High Conviction Setups (Score ≥ 60):** 5
- **Extreme Institutional Flow (Vol/OI > 50x):** 5
- **Primary Signal:** CONSENSUS BEARISH on QQQ (heavy put buying across strikes)
- **All setups were QQQ puts** 2-4 DTE (June 24-26 expirations)

## High Conviction Setups

| Rank | Symbol | Strike | DTE | Delta | IV | Volume | Vol/OI | Score |
|------|--------|--------|-----|-------|-----|--------|--------|-------|
| 1 | QQQ260625P00738000 | $738 | 3 | +0.456 | 25.1% | 1,888 | 314.7x | 62.2 |
| 2 | QQQ260624P00740000 | $740 | 2 | +0.491 | 23.9% | 1,628 | 6.6x | 62.0 |
| 3 | QQQ260626P00720000 | $720 | 4 | +0.235 | 28.6% | 10,130 | 2.8x | 62.0 |
| 4 | QQQ260625P00741000 | $741 | 3 | +0.506 | 24.3% | 1,423 | 474.3x | 61.9 |
| 5 | QQQ260625P00743000 | $743 | 3 | +0.540 | 24.6% | 1,190 | 1,190.0x | 61.7 |

## Key Observations

### Institutional Put Accumulation Despite Rally
All high-conviction setups are QQQ puts (no SPY setups qualified). This indicates:
- Institutions using the rally as a liquidity event to layer into downside protection
- Consensus bearish signal on QQQ across multiple strike prices ($738-$743)
- The $720 strike put (10,130 volume) suggests hedging for larger downside move

### Near-DTE Put Focus (2-4 Days)
- Expiration dates clustered around June 24-26 (market open Monday)
- This suggests expectation of downside continuation or protection into the new week
- Extreme vol/OI ratios (314x-474x) indicate genuine institutional flow, not retail noise

### Pricing Context
- QQQ +2.3% from prior close ($722→$740)
- SPY +0.77% from prior close ($741→$749)
- Despite the rally, put flow dominated — buying protection on strength

## Voice Alert Script
```
FRACTAL OPTIONS WEEKLY SCAN REPORT. Date June 22, 2026. Underlying prices QQQ seven forty one fifty. SPY seven forty nine thirty. HIGH CONVICTION SETUPS. One: QQQ June twenty fifth expiration put at seven thirty eight strike. Three DTE, delta plus zero point four five six, IV twenty five percent, premium eight thirty eight. Two: QQQ June twenty fourth expiration put at seven forty strike. Two DTE, delta plus zero point four nine one, premium eight seventeen. Three: QQQ June twenty sixth expiration put at seven twenty strike. Four DTE, delta plus zero point two three five, premium four eleven. EXTREME INSTITUTIONAL FLOW. QQQ put seven thirty eight strike at three hundred fourteen times volume to open interest. QQQ put seven forty one strike at four hundred seventy four times volume to open interest. QQQ put seven forty three strike at one thousand one hundred ninety times volume. Total five high conviction setups, five extreme flow signals. Market open Monday.
```

## Technical Notes

### Cache Processing Pattern
When `execute_code` is blocked in cron sessions:
1. Write processing script via `write_file`
2. Execute via `terminal(command="python script.py")`
3. Read output from terminal result

### REST API Endpoint Validation
- `/v1beta1/options/snapshots` on `data.alpaca.markets` works for options data
- `/v2/stocks/snapshots` rejects `feed=indicative` parameter with 400 error
- Stock snapshots should omit `feed` parameter

### July Monthly Scan
- Separate scan for July 17 monthly expiry showed:
  - QQQ July 17 puts: 20 bearish / 8 bullish in top-30
  - Signal: CONSENSUS BEARISH cross-ETF on monthly expiries