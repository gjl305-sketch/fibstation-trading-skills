# 15-Min Cycle — 2026-06-17 09:31 UTC

## Summary
Third consecutive cycle with critical infrastructure gaps and recurring bugs. All three crypto positions show BEARISH MACD(6,13,5) but histograms RISING (bullish divergence). Weekend volume collapse confirmed. XRP scale-out qty bug persists (3rd cycle). crypto-stop-monitor-1min cron STILL missing. Two equity positions without stops (EHGO -22.7%, SDOT +3.8% unprotected).

## Positions Analyzed

### Crypto Positions (3)

| Symbol | Qty | Entry | Current | P&L | MACD(6,13,5) | Hist Trend | Vol Ratio | Scale-Out Status |
|--------|-----|-------|---------|-----|--------------|------------|-----------|------------------|
| AAVEUSD | 54.385 | $74.53 | $75.58 | +1.41% | -0.290 / -0.215 (BEARISH) | UP (-0.103→-0.076) | 0.23x | 50% @ $78.26 ✓, 30% @ $81.98 ✓ |
| DOTUSD | 528.26 | $1.015 | $1.015 | -0.05% | -0.001 / -0.001 (BEARISH) | UP (-0.00076→-0.00035) | 0.41x | 50% @ $1.066 ✓, 30% @ $1.117 ✓ |
| XRPUSD | 0.393 | $1.14 | $1.204 | +5.61% | -0.004 / -0.005 (BEARISH) | UP (+0.00034→+0.00079) | 0.17x | **30% @ $1.254 qty=0.2356 (~60% ❌), 50% MISSING** |

### Equity Positions (4)

| Symbol | Qty | Entry | Current | P&L | Stop Order |
|--------|-----|-------|---------|-----|------------|
| ALOT | 183 | $28.50 | $28.48 | -0.07% | ✓ Stop @ $27.50 (GTC) |
| **EHGO** | 2003 | $5.31 | $4.105 | **-22.7%** | ❌ **NO STOP** |
| LPRO | 2000 | $3.11 | $3.115 | +0.16% | ✓ Stop @ $3.00 (GTC) |
| **SDOT** | 803 | $13.25 | $13.75 | +3.80% | ❌ **NO STOP** |

## Critical Issues

### 1. XRP Scale-Out Qty Bug — 3rd Consecutive Cycle
- **Cycle 04:21**: `scaleout-xrp-30pct-v2` qty=3.13 (~100% of position)
- **Cycle 08:27**: `scaleout-xrp-30pct-1750160001` qty=0.2356 (~60% of position)
- **Cycle 09:31**: Same buggy order persists, 50% order still missing
- **Root cause**: Order placement logic miscalculates 30% qty and skips 50% order
- **Fix required**: Cancel buggy order → place 50% FIRST (~0.196) → place 30% SECOND (~0.118) with timestamp client_order_ids

### 2. crypto-stop-monitor-1min Cron STILL MISSING
- Not found in `hermes cron list` across multiple cycles
- No 1-minute programmatic stop enforcement since at least 2026-06-16
- Only protection: scale-out limit orders + manual 15-min cycle
- **Action**: `hermes cron create --name crypto-stop-monitor-1min --schedule "*/1 * * * *" --script crypto-stop-monitor.py --no-agent`

### 3. Equity Positions Without Stops
- **EHGO**: -22.7% drawdown, NO stop loss (high risk of further loss)
- **SDOT**: +3.8% profit, NO stop loss (profit unprotected)
- Mandatory stop-loss rule from 2026-06-09 not being enforced in cycles
- **Fix**: Place stop-limit at -5% from current price for both immediately

## Market Context
- **CoinGecko Scanner**: No major pairs >3% 1h change
  - BTC: +0.48%, ETH: +0.02%, SOL: +0.29%, XRP: +0.12%, ADA: -0.14%, LINK: +0.29%
- **Weekend Volume Collapse**: All 3 crypto positions vol_ratio < 0.5x (AAVE 0.23x, DOT 0.41x, XRP 0.17x)
- **MACD Divergence**: All 3 positions BEARISH MACD but histograms RISING toward zero — selling pressure exhausting
- **Position Capacity**: 3 crypto positions = at Pool Strategy max (3), no new entries allowed

## Actions Taken
- Voice alert generated: `MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260617_093115.mp3`
- Cycle report delivered with enriched format (crypto + equity positions, scale-out validation, notes)
- Mandatory checklist items 6, 7, 8 flagged as FAILED in cycle report

## Next Actions (Priority Order)
1. Cancel XRP buggy scale-out order → place correct 50% (~0.196) @ ~$1.254 and 30% (~0.118) @ ~$1.290 with timestamp client_order_ids
2. Recreate `crypto-stop-monitor-1min` cron for 1-min stop protection
3. Place mandatory -5% stops on EHGO and SDOT equity positions
4. Monitor MACD histograms — if they cross above zero, watch for volume confirmation before any action

## Technical Notes
- MCP bars fetched individually (confirmed: multi-symbol query returns only 2/10 symbols)
- MACD(6,13,5) computed from 24 bars using validated Python template
- Volume ratios computed from bar volume data (last 3 bars avg / 24h avg)
- All 24 bars returned for each individual query