# Free Market Data Sources for Backtesting

Available in this environment (zero cost, no additional API keys needed).

## 1. Yahoo Finance (via yfinance v1.4.1)

Installed in `.venv`. Free, unlimited requests.

| Granularity | Max Lookback | Use For |
|-------------|-------------|---------|
| 1m | 8 days | Intraday scalping, short-term entry timing |
| 5m / 15m / 30m | 60 days | Multi-day scalping, intraday pattern analysis |
| 1h | 730 days | Swing trading, daily momentum |
| 1d / 1wk / 1mo | Max (decades) | Long backtests, portfolio optimization |

**Caveats:**
- yfinance 1.4.1+ returns **MultiIndex columns**: `('Close', 'SNOW')` not `'Close'`.
  Access with `df[('Close', 'SNOW')]` or `df.xs('Close', axis=1, level=0)`.
  Old scripts using `df['Close']` will error with KeyError.
- 1m data only available for ~8 contiguous days per request.
- Some tickers may return "possibly delisted" errors for certain periods.
- The `yf.download()` period/interval combo matters: `period='5d', interval='15m'` works,
  but `period='1y', interval='15m'` returns "last 60 days only".

## 2. Alpaca Markets Data API (free paper tier)

Package: `alpaca-py 0.43.4` installed. API key/secret configured in config.yaml.

| Endpoint | Data | Limits |
|----------|------|--------|
| `/v2/stocks/{symbol}/bars` | Historical OHLCV (1min-1day) | 1M req/min free tier |
| `/v2/stocks/{symbol}/quotes` | NBBO quotes | Same |
| `/v2/stocks/{symbol}/trades` | Trade ticks | Same |
| `/v2/stocks/snapshots` | Current snapshot | Same |
| `/v1beta1/options/snapshots` | Options chains | Same |

**Notes:**
- Paper trading key (`PK3YQCQ9AO80`) works for both trading + market data.
- `/v2/stocks/movers` was 404 on paper — use Yahoo for gainers/screeners instead.
- Stock snapshot endpoints return 403 on paper accounts — use Yahoo as fallback.

## 3. Alpha Vantage (API key: NFKX0R2...)

Free tier: 5 calls/min, 500 calls/day.

| Function | Data | Use Case |
|----------|------|----------|
| `TIME_SERIES_DAILY` | Daily OHLCV | Portfolio enrichment |
| `GLOBAL_QUOTE` | Current price + change | Quick quotes |
| `OVERVIEW` | Market cap, PE, 52w range | Fundamentals for scanner scoring |

## 4. TradingView Screener (via vision-scanner skill)

Web-based screener for real-time gainers/losers/volume scans.
- No API key needed
- Accessed via the TradingView widget or custom screener endpoints
- Best for: finding today's top movers, market scanning

## Preferred Data Pipeline

```
Momentum scalping backtest:
  1. Find top movers → Yahoo Finance screener (most_actives / day_gainers)
  2. Get price data → yfinance.download() with daily bars
  3. Simulate scalping → daily OHLC with gap-up entry + target/stop exit
  4. For intraday refinement → yfinance 15m bars (last 60 days)

Scanner optimization:
  1. Trade outcomes → trade_outcomes.json (51 trades as of 2026-06-15)
  2. Current market state → Alpaca /v2/account + /v2/positions
  3. Market snapshots → Alpaca /v2/stocks/snapshots
  4. Gainers → fall back to trade data only (movers endpoint unreliable)
```