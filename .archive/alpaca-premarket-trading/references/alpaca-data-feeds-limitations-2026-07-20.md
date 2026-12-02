# Alpaca Data Feeds Limitations (2026-07-20)

## WebSocket (wss://stream.data.alpaca.markets)

**Status**: HTTP 404 on free/paper tier

Both v1 and v2 WebSocket endpoints reject connections:
```
[ws] Trying wss://stream.data.alpaca.markets/v2...
[ws] wss://stream.data.alpaca.markets/v2 failed: server rejected WebSocket connection: HTTP 404
[ws] Trying wss://stream.data.alpaca.markets/v1...
[ws] wss://stream.data.alpaca.markets/v1 failed: server rejected WebSocket connection: HTTP 404
```

**Keys tested**: AKXCFDLBG2B5B4DXEPVPVID2ER (live data key from .env)
**Account**: PA3KYCQ9AO80 (paper, ACTIVE, crypto ACTIVE, options level 3)

This is NOT a transient error. Free tier does not support WebSocket data feeds.

## REST Snapshots (/v2/stocks/snapshots)

**Status**: Works for stocks, FAILS for crypto

```bash
# Stocks — works:
curl -H "APCA-API-KEY-ID: PK7..." "https://data.alpaca.markets/v2/stocks/snapshots?symbols=AAPL,QQQ,SPY"
# Returns: { "AAPL": { "dailyBar": {...}, "latestTrade": {...}, "latestQuote": {...} } }

# Crypto — FAILS with 400:
curl -H "APCA-API-KEY-ID: PK7..." "https://data.alpaca.markets/v2/stocks/snapshots?symbols=BTC/USD,ETH/USD"
# Returns: HTTP 400 Bad Request
```

**Fix**: Filter crypto symbols from stock queries:
```python
stock_symbols = [s for s in symbols if "/" not in s]
```

## REST Account/Positions

**Status**: Works on paper tier

```bash
# Account:
curl -H "APCA-API-KEY-ID: PK7..." "https://paper-api.alpaca.markets/v2/account"
# Returns: { "account_number": "PA3KYCQ9AO80", "status": "ACTIVE", ... }

# Positions:
curl -H "APCA-API-KEY-ID: PK7..." "https://paper-api.alpaca.markets/v2/positions"
# Returns: [{ "symbol": "CRNX", "qty": -1000, ... }]
```

## Recommended Approach

For real-time market data on Alpaca free tier:
1. **Stocks**: REST polling every 5-10s via `/v2/stocks/snapshots`
2. **Crypto**: CoinGecko API (`/api/v3/coins/markets`) for volume/price
3. **WebSocket**: Not available — do not attempt
4. **Alpaca MCP tools**: Use for account/positions/orders, NOT for live price data

Script: `alpaca_market_stream.py` in `~/AppData/Local/hermes/scripts/`
