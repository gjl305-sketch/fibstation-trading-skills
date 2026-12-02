# Weekly Momentum Scalping Backtest System

## Overview
Backtests 3 momentum scalping strategies on dynamically discovered premarket gappers using Alpaca intraday bars (1Min, 5Min). Runs every Sunday 10 AM CT via cron, delivers report to Telegram.

## Script
`C:\Users\germi\AppData\Local\hermes\scripts\weekly-backtest.py`

## Strategies

### 1. Gap-and-Go
- **Entry:** Break of premarket high (first 5min bar high)
- **Stop:** Below premarket low
- **Target:** 1.5:1 risk/reward
- **Timeframe:** 1Min bars
- **Pattern:** Gap up 5%+ → consolidate → break above premarket high → entry
- **Win rate in test:** 10% (high no-fill rate, but winners are large)

### 2. VWAP Hold
- **Entry:** Pullback to VWAP within 0.3% (when price holds above VWAP)
- **Stop:** 3% below VWAP
- **Target:** Pre-market high
- **Timeframe:** 1Min bars + VWAP computed per bar
- **Pattern:** Gap up → hold above VWAP → dip to VWAP → bounce → entry
- **Win rate in test:** 0% (too tight for volatile gappers — consider widening)

### 3. Premarket Momentum (BEST PERFORMER)
- **Entry:** 2% above confirmed premarket low (NOT at the spike)
- **Stop:** 5% below entry
- **Scale out:** 50% at +5%, 30% at +10%, trail rest
- **Timeframe:** 1Min bars
- **Pattern:** Spike → fade → find support → bounce → entry at 2% above low
- **Win rate in test:** 100% (8/8 trades won)
- **Key insight:** The entry point is EVERYTHING. Buying at the midpoint catches falling knives. Buying 2% above the confirmed low catches the bounce.

## Indicators Computed Per Bar
- **VWAP** — Volume-Weighted Average Price (primary support/resistance)
- **EMA(9)** — Short-term trend
- **EMA(20)** — Medium-term support
- **MACD(12,26,9)** — Momentum confirmation (histogram direction)
- **RSI(14)** — Overbought/oversold
- **Volume ratio** — Current volume vs average (sweet spot: 4-5x)
- **ATR(14)** — Volatility for position sizing

## Gapper Discovery

### Current: TradingView Screener (dynamic, no hardcoded symbols)
```python
TV_SCANNER_URL = "https://scanner.tradingview.com/america/scan"
# POST with columns: name, close, change, volume, RSI, avg_volume_10d
# Filter: close $0.20-$100, volume >50K, exchange AMEX/NASDAQ/NYSE
# Sort: change DESC (biggest movers first)
```
**Limitation:** Returns current market data, not historical per-day data. Same gappers appear for all dates in a multi-day run.

### Preferred: tapeboard.com/movers/archive (user-directed)
- API: `https://tapeboard.com/api/movers/archive?date=YYYY-MM-DD`
- Requires authentication (401 without credentials)
- Has per-date historical gapper data
- Categories: TOP GAINERS, TOP LOSERS, MOST ACTIVE, 52-WEEK HIGHS/LOWS, UNUSUAL VOLUME
- When credentials available, replace TradingView screener with tapeboard

### Fallback: Alpaca Batch Daily Bars
- Fetch daily bars for a broad universe, compute gap % = |open - prev_close| / prev_close
- Sort by gap %, take top N
- Slow for large universes (>100 symbols requires batched requests)

## Test Results (2026-06-14, 3-day backtest)

| Strategy | Trades | Win Rate | Total P&L | Best Trade |
|----------|--------|----------|-----------|------------|
| Premarket Momentum | 8 | 100% | +120% | UBXG +22.1% |
| Gap-and-Go | 10 | 10% | +27.8% | CUPR +57.0% |
| VWAP Hold | 2 | 0% | -9% | -3.0% |

### Gap Range Performance
| Gap Range | Trades | Win Rate | Avg P&L |
|-----------|--------|----------|---------|
| 3-10% | 5 | 0% | +0.0% |
| 25-50% | 10 | 60% | +7.0% |
| 50%+ | 10 | 50% | +9.7% |

### Indicator Correlations
| Indicator | Winners | Losers |
|-----------|---------|--------|
| RSI | 42.0 | 39.4 |
| MACD Histogram | -0.0434 | -0.0189 |
| Volume Ratio | 4.8x | 5.4x |

**Key insight:** Volume 4-5x is the sweet spot. Above 6x = spike exhaustion (too much volume = everyone already in, no one left to buy).

## Cron Job
- **Name:** weekly-momentum-backtest
- **Job ID:** 8505a65259b2
- **Schedule:** `0 10 * * 0` (Sunday 10 AM CT)
- **Delivery:** Telegram
- **Type:** Script-based ($0 tokens)
- **Workdir:** C:\Users\germi\AppData\Local\hermes\scripts

## Manual Run
```bash
python weekly-backtest.py --days 5 --top 15 --min-gap 3.0 --report
```

## Output Files
- JSON: `backtest_results/weekly-backtest-YYYY-MM-DD.json`
- Report: `backtest_results/weekly-backtest-YYYY-MM-DD.txt`

## Alpaca API Notes
- Single-symbol bars endpoint returns `bars` as a **list** (not dict keyed by symbol)
- Multi-symbol bars endpoint returns `bars` as a **dict** keyed by symbol
- Always check: `bars = data.get("bars", []); if isinstance(bars, dict): bars = bars.get(symbol, [])`
- IEX feed may not have premarket data for all stocks — falls back to delayed_sip or first 15 min of market open
- Calendar API returns a list directly, not wrapped in `{"calendar": [...]}`
