# Alpaca Free Tier Limitations (2026-07-20)

## WebSocket Streaming
- **HTTP 404 on wss://stream.data.alpaca.markets/v2** — free tier does NOT support WebSocket streaming
- **Fallback**: REST polling via `alpaca_market_stream.py` (10s interval)
- **Crypto**: Also 404 on WebSocket — use REST snapshots only

## Bars Endpoint
- **Must pass `start_date` parameter** — without it, free tier returns only today's bars (near-empty)
- **5-min bars**: 30-day coverage, use for broader lookback
- **1-min bars**: 7-day coverage, use for granularity
- **Format**: `GET /v2/stocks/{symbol}/bars?timeframe=5Min&start=2026-07-15T00:00:00Z&feed=iex`

## News Feed
- **`since` parameter causes 400 Bad Request** — do NOT use
- **Workaround**: Fetch all news, then filter by timestamp client-side
- **Content**: Mostly analyst ratings (price targets), NOT high-impact catalysts
- **Use case**: Confirmation only, NOT for early detection

## Snapshots
- **Return stale data during pre-market** — show previous close, not current price
- **Never trust for gap detection** — use TradingView scanner API instead
- **Use case**: Account positions and balances only

## Account Data
- **Paper account**: Long-only (no shorting)
- **Crypto**: Active (BTC/ETH/SOL/XRP)
- **Positions count**: Must filter by `asset_class == "us_equity"` to avoid crypto inflating counts

## Recommendations
1. Use TradingView scanner API for live market data
2. Use yfinance for price verification
3. Use World Monitor RSS for catalyst detection
4. Use Alpaca REST only for order execution and account data
