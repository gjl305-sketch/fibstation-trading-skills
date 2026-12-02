# Alpaca WebSocket Reference

## Endpoints

| Stream | URL | Auth | Notes |
|--------|-----|------|-------|
| Trade updates | `wss://paper-api.alpaca.markets/stream` | `listen` action | Binary frames on paper |
| Trade updates | `wss://api.alpaca.markets/stream` | `listen` action | Live account |
| Stocks | `wss://stream.data.alpaca.markets/v2/iex` | `subscribe` action | IEX feed (free) |
| Stocks | `wss://stream.data.alpaca.markets/v2/sip` | `subscribe` action | SIP feed (paid) |
| Crypto | `wss://stream.data.alpaca.markets/v1beta3/crypto/us` | `subscribe` action | Alpaca US exchange |
| Crypto | `wss://stream.data.alpaca.markets/v1beta3/crypto/us-1` | `subscribe` action | Kraken US |
| News | `wss://stream.data.alpaca.markets/v1beta1/news` | `subscribe` action | All market news |

## Authentication

```json
{
  "action": "auth",
  "key": "YOUR_API_KEY",
  "secret": "YOUR_SECRET_KEY"
}
```

Response:
```json
{"stream": "authorization", "data": {"status": "authorized"}}
```

## Trade Updates (listen action)

```json
{"action": "listen", "data": {"streams": ["trade_updates"]}}
```

Events: `new`, `fill`, `partial_fill`, `canceled`, `expired`, `done_for_day`, `replaced`

## Market Data (subscribe action)

```json
{
  "action": "subscribe",
  "trades": ["AAPL", "TSLA"],
  "quotes": ["AAPL"],
  "bars": ["AAPL"]
}
```

Message types: `t` (trade), `q` (quote), `b` (bar), `o` (orderbook)

## Crypto (v1beta3)

```json
{
  "action": "subscribe",
  "trades": ["BTC/USD", "ETH/USD"],
  "quotes": ["BTC/USD"],
  "bars": ["BTC/USD"],
  "orderbooks": ["BTC/USD"]
}
```

**Note**: Crypto uses `BTC/USD` format, not `BTCUSD`.

## 24/5 Stock Trading

Overnight session: 8:00 PM - 4:00 AM ET
- Only limit orders supported
- TIF: `day` or `gtc`
- 2x margin (no day trading buying power)
