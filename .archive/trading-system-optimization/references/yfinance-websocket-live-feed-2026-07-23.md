# yfinance WebSocket Live Data Feed (2026-07-23)

## Setup
```bash
pip install yfinance websockets protobuf
```

## API (verified from docs)
```python
from yfinance.live import WebSocket  # NOT SyncWebSocket — that name doesn't exist

def on_quote(msg):
    print(msg)  # {'symbol': 'AAPL', 'price': 322.80, 'change': -1.5, ...}

ws = WebSocket()
ws.subscribe(["AAPL", "MSFT", "BTC-USD", "ETH-USD"])
ws.listen(message_handler=on_quote)
```

### Context Manager Pattern
```python
import yfinance as yf
with yf.WebSocket() as ws:
    ws.subscribe(["AAPL", "BTC-USD"])
    ws.listen(message_handler)
```

## Deployment
- `live-data-feed.py` on port 5003
- Subscribes to top 14 symbols (default watchlist)
- Feeds prices to daemon via HTTP API
- Daemon proxies at `/prices` endpoint

## Limitations
- Yahoo Finance data only (no Alpaca L2, no Moomoo)
- No order book depth
- Price updates only (no fundamental data in stream)
- Subscription limit: ~100 symbols per connection
- Re-subscribe every 15 seconds (built into WebSocket class)

## Fallback
If WebSocket fails, falls back to yfinance polling every 10s via `yf.download()`.
