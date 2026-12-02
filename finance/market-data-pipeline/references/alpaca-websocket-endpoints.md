# Alpaca WebSocket Endpoints Reference

## Trade Updates (order lifecycle)
- **Paper:** `wss://paper-api.alpaca.markets/stream`
- **Live:** `wss://api.alpaca.markets/stream`
- Binary frames on paper, text on live
- Auth: `{"action":"auth","key":"...","secret":"..."}`
- Subscribe: `{"action":"listen","data":{"streams":["trade_updates"]}}`
- Events: fill, partial_fill, canceled, expired, new, replaced, rejected, done_for_day

## Stock Market Data
- **IEX (free):** `wss://stream.data.alpaca.markets/v2/iex`
- **SIP (paid):** `wss://stream.data.alpaca.markets/v2/sip`
- **Test:** `wss://stream.data.alpaca.markets/v2/test` (symbol: FAKEPACA)
- Channels: trades, quotes, bars, updatedBars, dailyBars
- Does NOT support crypto symbols

## Crypto Market Data
- **Alpaca US:** `wss://stream.data.alpaca.markets/v1beta3/crypto/us`
- **Kraken US:** `wss://stream.data.alpaca.markets/v1beta3/crypto/us-1` (23 states)
- **Kraken EU:** `wss://stream.data.alpaca.markets/v1beta3/crypto/eu-1`
- Channels: trades, quotes, bars, dailyBars, updatedBars, orderbooks
- Orderbook: full book on subscribe (r:true), incremental updates after
- 24/7 availability

## News Stream
- **URL:** `wss://stream.data.alpaca.markets/v1beta1/news`
- Subscribe: `{"action":"subscribe","news":["*"]}` or specific symbols
- Message type `n`: headline, summary, author, symbols[], source, url

## Key Differences
| Feature | Stocks | Crypto | News |
|---------|--------|--------|------|
| URL path | v2/{feed} | v1beta3/crypto/{loc} | v1beta1/news |
| Subscribe | trades/quotes/bars | trades/quotes/bars/orderbooks | news |
| Orderbook | No | Yes | No |
| Hours | 24/5 | 24/7 | 24/7 |

## Pitfalls
- Crypto URL is v1beta3, NOT v2 — IEX/SIP feeds reject crypto symbols
- Connection limit 1 per endpoint — can't have multiple clients on same stream
- listen action for trade_updates, subscribe for market data — different shapes
- hermes mcp add --env may drop keys — verify with grep on config.yaml
