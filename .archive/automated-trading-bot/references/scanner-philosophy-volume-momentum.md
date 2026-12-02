# Scanner Philosophy: Volume & Momentum as Primary Filters

## Session: 2026-06-09

## Problem

The crypto trading bot (`crypto-trading-bot-scanner.py`) was accumulating positions without real conviction:
- Buying on CoinGecko sparkline MACD (too low resolution)
- Sorting by `abs(1h change)` (could buy falling coins)
- Only checking if volume > $5M absolute (existence ≠ spike)
- Setting take-profit targets 5-13% above entry that never filled
- 16 open limit sell orders, zero filled

The equity scanner (`stock-gapper-trader.py`) had a similar gap:
- Using daily bars for MACD and volume checks
- For a 3-minute scalp, daily MACD tells you nothing about intraday conviction
- A stock can gap 10% on a news headline with zero volume confirmation

## User's Core Principle

> "Volume and momentum are main indicators."

This means: **if volume isn't confirming the move and momentum isn't real, don't buy.** Not "also check volume" — volume is the PRIMARY gate. Momentum is SECONDARY. Everything else (MACD, spread, patterns) is CONFIRMATION.

## Fix Applied (Crypto)

Rewrote `crypto-trading-bot-scanner.py`:

| Before (broken) | After (fixed) |
|-----------------|---------------|
| Volume > $5M absolute | Volume spike: last 3 bars > 1.5× 24h hourly average |
| abs(1h change) > 1% | Price up in 1h AND RSI < 70 |
| MACD on CoinGecko sparkline | MACD on real Alpaca 1h candles |
| Take profit: +5-13% (never filled) | Take profit: +3% (quick flip) |
| Stop loss: -8% | Stop loss: -5% |
| Position size: 5% | Position size: 3% |

Result: scanner returned `[SILENT]` — zero coins passed all three gates. This is correct behavior.

## Gap Identified (Equity)

The `stock-gapper-trader.py` uses daily bars for MACD and relative volume. For intraday scalps, this is the wrong timeframe. A future fix should:
1. Use 1-min or 5-min bars for MACD + volume
2. Check volume spike on intraday data (not daily average)
3. Confirm price holding above VWAP (institutional support)
4. Not bypass MACD when bar data is missing (reject instead)

## Design Pattern for All Scanners

```
GATE 1 (PRIMARY): Volume spike
  - Is current volume > 1.5× average?
  - No? → SKIP. No volume = no conviction.

GATE 2 (SECONDARY): Momentum  
  - Is price trending up?
  - Is RSI not overbought?
  - No? → SKIP. No momentum = no follow-through.

GATE 3 (CONFIRM): Technical signal
  - MACD bullish on real candles (not sparkline)
  - Price above VWAP (if available)
  - No? → SKIP. No confirmation = no entry.

All three pass → ENTRY with tight targets (quick flip).
```
