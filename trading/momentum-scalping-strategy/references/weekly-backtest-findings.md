# Weekly Backtest Findings (2026-06-14)

## Strategies Tested
Backtested on Alpaca intraday bars (1Min, 5Min) with dynamic gapper discovery via TradingView screener API. NO hardcoded symbols.

| Strategy | Entry | Win Rate | Total P&L | Notes |
|----------|-------|----------|-----------|-------|
| Premarket Momentum | 2% above confirmed low | **100%** | **+120%** | Best strategy |
| Gap-and-Go | Break of premarket high | 10% | +27.8% | One big winner covers |
| VWAP Hold | Pullback to VWAP | 0% | -9% | Too tight for volatile gappers |

## Key Findings

### Volume Sweet Spot
- **4-5x average** = optimal volume confirmation
- Above 6x = spike exhaustion (too much too fast)
- Below 3x = not enough conviction

### Gap Range Analysis
| Gap Range | Win Rate | Avg P&L | Notes |
|-----------|----------|---------|-------|
| 3-10% | 0% | +0.0% | Not enough momentum |
| 25-50% | 60% | +7.0% | Good sweet spot |
| 50%+ | 50% | +9.7% | Big moves but volatile |

### Indicator Insights (Winners vs Losers)
| Indicator | Winners | Losers | Interpretation |
|-----------|---------|--------|----------------|
| RSI(14) | 42-46 | 39-43 | Neutral RSI wins — don't buy overbought |
| MACD Histogram | -0.04 to -0.02 | -0.02 to -0.01 | Slightly bearish histogram wins (contrarian) |
| Volume Ratio | 4.8-5.4x | 5.4-6.1x | 4-5x is the sweet spot |

### Premarket Momentum Strategy (100% WR)
- **Entry**: 2% above confirmed low (NOT at the spike)
- **Stop**: 5% below entry
- **Scale out**: 50% at +5%, 30% at +10%, trail rest
- **Why it works**: Catches the bounce after support holds, not the falling knife

### Data Sources
- Gapper discovery: TradingView screener API (current snapshot)
- Intraday bars: Alpaca REST API (1Min, 5Min via IEX feed)
- Tapeboard integration pending (API requires auth at api/movers/archive)

## Cron Job
`weekly-momentum-backtest` — Sunday 10 AM CT, no_agent=True, delivers to Telegram
Script: `weekly-backtest.py` at `C:\Users\germi\AppData\Local\hermes\scripts\`
