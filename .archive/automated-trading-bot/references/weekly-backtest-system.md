# Weekly Backtest System (Added 2026-06-14)

## Overview
Sunday backtest of momentum scalping strategies on premarket gappers. Uses Alpaca intraday bars (1Min, 5Min) with VWAP, EMA(9/20), MACD(12,26,9), RSI(14), Volume ratio, ATR(14).

## Script
`weekly-backtest.py` at `C:\Users\germi\AppData\Local\hermes\scripts\`

## Cron Job
`weekly-momentum-backtest` — Sunday 10 AM CT, no_agent=True, script-based, delivers to Telegram.

## Dynamic Gapper Discovery
Uses TradingView screener API (`scanner.tradingview.com/america/scan`) — NO hardcoded symbols.
Returns current snapshot (not historical per-day data). For historical, user wants tapeboard.com/movers/archive (requires auth).

## Strategies

| Strategy | Entry | Stop | Target | Backtest Result |
|----------|-------|------|--------|-----------------|
| Premarket Momentum | 2% above confirmed low | 5% below entry | Scale 50/30/20 | **100% WR, +120% P&L** |
| Gap-and-Go | Break of premarket high | Below premarket low | 1.5:1 R:R | 10% WR but +27.8% (one big winner) |
| VWAP Hold | Pullback to VWAP | Below VWAP | Premarket high | 0% WR (too tight for volatile gappers) |

## Key Findings

- **Volume sweet spot**: 4-5x average. Above 6x = spike exhaustion.
- **Gap 25-50%**: 60% WR, avg +7.0%
- **Gap 50%+**: 50% WR, avg +9.7%
- **Gap 3-10%**: 0% WR (not enough momentum)
- **Winners avg RSI**: 46.3 (neutral, not overbought)
- **Winners avg Volume Ratio**: 4.8-5.4x

## Indicators Computed
- VWAP (Volume-Weighted Average Price)
- EMA(9) — short-term trend
- EMA(20) — medium-term support
- MACD(12,26,9) — momentum confirmation
- RSI(14) — overbought/oversold
- Volume ratio — current vs average
- ATR(14) — volatility for position sizing

## Alpaca Bar Availability
- 1Min bars: Available for all stocks with IEX feed
- 5Min bars: Available for all stocks with IEX feed
- Bars start from market open (12:00 UTC / 8:00 AM ET), not premarket
- Some micro-caps have no bars — script handles gracefully

## Limitations
- TradingView screener returns current snapshot, not historical per-day data
- Tapeboard integration pending (API requires auth)
- TradingView widget loads in browser but JS execution doesn't work in headless mode (bot detection)

## Usage
```bash
python weekly-backtest.py --days 5 --top 15 --report
python weekly-backtest.py --days 10 --symbol AAPL
```

## Results Storage
`backtest_results/weekly-backtest-YYYY-MM-DD.json` and `.txt`
