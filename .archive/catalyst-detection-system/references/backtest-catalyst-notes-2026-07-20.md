# Germ Strategy Backtest & Catalyst Notes (2026-07-20)

## Backtest Results
- 22 trades, 5 days, 59.1% WR, PF 0.95
- Total P&L: -2.63% (avg win +3.61%, avg loss -5.50%)
- Ratchet ladder: 8 trades locked at +3.0% avg
- Hard stops: -6.54% avg loss
- Problem: avg loss > avg win — need tighter stops or bigger winners

## Backtest Pitfalls
1. **TradingView symbols need stripping**: Scanner returns `NASDAQ:AAPL` — split on `:`, take last part
2. **Alpaca bars need `start_date`**: Always pass `start=<YYYY-MM-DD>T00:00:00Z` (free tier)
3. **5-min bars**: 30-day coverage, use first for broader lookback
4. **`prev_close` None for small caps**: Fallback to first bar's open price
5. **Parameter drift**: stock-gapper-trader.py has stale values (MIN_GAP_PCT=5, MIN_REL_VOL=3) vs skill (30%, 5x)

## Catalyst Detection (see catalyst-detection-system skill)
- Alpaca news = post-hoc (Benzinga recaps arrive AFTER the move)
- World Monitor (port 3100) = 500+ RSS feeds with earlier signals
- SEC EDGAR (8-Ks, S-1s) = earliest signals, hours before mainstream
- Pre-4AM earnings = gap catalysts before market open

## Risk Management Gap
- Every position MUST have stop loss — no exceptions
- BIYA: -25% with no stop loss (Jul 20, 2026)
- ATR stops (3.0x/3.5x) > fixed % stops for sub-$2 stocks

## Scripts Created This Session
- `germ_backtest.py` — backtest engine with ATR ratchet
- `premarket_catalyst_scanner.py` — catalyst detection
- `alpaca_market_stream.py` — REST market data (free tier compatible)
