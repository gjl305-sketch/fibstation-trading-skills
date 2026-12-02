---
name: multi-broker-streaming
category: trading
description: 'Unified WebSocket/SSE streaming across Alpaca (StockDataStream via alpaca-py), Tradier (SSE stream.tradier.com), and Moomoo (OpenD Level 2/3). Real-time quotes, trades, bars, order books, and broker queue data in a single callback interface.'
---

# Multi-Broker Streaming

**Class-level skill** for real-time market data streaming across all connected brokers.

## When This Applies

- Setting up or maintaining real-time data feeds
- Adding new streaming endpoints (Alpaca, Tradier, Moomoo)
- Debugging WebSocket/SSE connections
- Consolidating data from multiple brokers into one stream
- Switching between IEX/SIP/Alpaca feeds

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                  MultiBrokerStream                     │
│  ┌─────────────────┐  ┌──────────────┐  ┌─────────┐  │
│  │ AlpacaDataStream │  │TradierDataSt │  │ Moomoo  │  │
│  │ - StockDataStream│  │ - SSE events  │  │ - OpenD │  │
│  │ - IEX/SIP quotes │  │ - trade/quote│  │ - L2/L3 │  │
│  │ - trades, bars   │  │ - account ev │  │ - order  │  │
│  └─────────────────┘  └──────────────┘  └─────────┘  │
│                      │                                │
│              Unified callback(data)                    │
└──────────────────────────────────────────────────────┘
```

## Streaming Providers

### Alpaca — StockDataStream (WebSocket)

```python
from alpaca.data.live import StockDataStream

stream = StockDataStream(api_key, secret_key, feed='iex')  # 'iex' = free, 'sip' = paid
stream.subscribe_quotes(handler, 'AAPL', 'NVDA')
stream.subscribe_trades(handler, 'AAPL')
stream.subscribe_bars(handler, 'NVDA', 'AAPL')
stream.run()
```

**Feed Types:**
- `iex` — Free, IEX-only quotes. Limited symbols, lower volume
- `sip` — Paid, full SIP (all exchanges). Requires Alpaca paid plan

> **⚠️ FREE TIER WEBSOCKET LIMITATION (2026-07-20):** Both `wss://stream.data.alpaca.markets/v2` and `/v1` return HTTP 404 on free/paper tier accounts. StockDataStream from alpaca-py will fail with "server rejected WebSocket connection: HTTP 404". This is a durable platform limitation. **Workaround**: Use REST polling via `/v2/stocks/snapshots?symbols=AAPL,QQQ,SPY` every 5-10 seconds. Script: `alpaca_market_stream.py` in `~/AppData/Local/hermes/scripts/`. See `alpaca-premarket-trading` skill → `references/alpaca-data-feeds-limitations-2026-07-20.md` for full details.

**Available Streams:**
- `subscribe_quotes(handler, *symbols)` — Real-time NBBO quotes
- `subscribe_trades(handler, *symbols)` — Real-time trade prints
- `subscribe_bars(handler, *symbols)` — Real-time minute bars
- `subscribe_daily_bars(handler, *symbols)` — Real-time daily bars
- `subscribe_statuses(handler, *symbols)` — Corporate actions
- `subscribe_lulds(handler, *symbols)` — LULD (Limit Up Limit Down)
- Unsubscribe: `unsubscribe_*` methods available

**Crypto:**
```python
from alpaca.data.live import CryptoDataStream
crypto = CryptoDataStream(api_key, secret_key)
crypto.subscribe_quotes(handler, 'BTC/USD')
crypto.subscribe_trades(handler, 'ETH/USD')
crypto.run()
```

### Tradier — SSE Streaming (Recommended)

```bash
curl -s -N "https://stream.tradier.com/v1/markets/events?token=$TOKEN&symbols=QQQ,SPY&events=trade,quote"
```

**Events:** `trade` (prints), `quote` (NBBO), `timesale` (minute aggregate)

Python using `sseclient-py`:
```python
import sseclient, requests

resp = requests.get("https://stream.tradier.com/v1/markets/events",
    params={"token": token, "symbols": "QQQ,SPY", "events": "trade,quote"},
    headers={"Accept": "text/event-stream"}, stream=True)
client = sseclient.SSEClient(resp)
for event in client.events():
    data = json.loads(event.data)  # quote or trade JSON
```

**Legacy WebSocket:** `wss://ws.tradier.com/v1/streaming?token=$TOKEN`
Requires creating a session first via `POST /v1/accounts/{id}/sessions/create`.

### Moomoo — OpenD Level 2/3

Uses the Moomoo SDK with OpenD gateway on port 11111.

```python
from moomoo import OpenQuoteContext, Option
ctx = OpenQuoteContext(host='127.0.0.1', port=11111)
ret, data = ctx.get_stock_quote(['US.AAPL', 'US.NVDA'])
# L2 data:
ret, depth = ctx.get_order_book('US.AAPL')  # bid/ask depth
ret, brokers = ctx.get_broker_queue('US.AAPL')  # broker queue
```

**Subscriptions:** `QUOTE`, `ORDER_BOOK`, `BROKER_QUEUE`, `TICKER`

**Pitfall:** Moomoo SDK spawns non-daemon threads. Always close the context in a `finally` block or process won't exit cleanly.

**Pitfall:** Moomoo SDK may not be installed in the active Python venv. If `GET /api/streams/status` shows `"moomoo:market": {"state": "offline", "degraded_reason": "...No module named 'moomoo'"}`, install with:
```bash
python -m pip install --no-build-isolation moomoo-api
```
Standard `pip install moomoo-api` fails on Windows due to build isolation triggering protobuf binding build errors. The `--no-build-isolation` flag is required. Verify: `python -c "import moomoo; print(moomoo.__version__)"`. Alpaca and Tradier streams continue working without moomoo installed.

### Alpaca — Account trade_updates (TradingStream, NOT StockDataStream)

For **account/order events** (fills, partial_fills, cancellations, rejections) use
`alpaca.trading.stream.TradingStream` — this is a DIFFERENT stream from the market
data `StockDataStream` above, and connects to a different host:
`wss://paper-api.alpaca.markets/stream` (paper) vs `wss://api.alpaca.markets/stream`
(live). The market-data host (`stream.data.alpaca.markets`) does NOT carry
`trade_updates`.

```python
from alpaca.trading.stream import TradingStream

async def update_handler(data):   # handler MUST be a coroutine
    print(data.event, data.order.symbol, data.price, data.qty)

trading_stream = TradingStream(api_key, secret_key, paper=True)
trading_stream.subscribe_trade_updates(update_handler)
trading_stream.run()              # BLOCKING — asyncio.run; run in a daemon thread
```

**Key facts learned 2026-08-05** (see `references/alpaca-tradingstream-broadcast-2026-08-05.md`):
- `subscribe_trade_updates(handler)` requires an **async** handler (`_ensure_coroutine` rejects sync callables).
- `run()` is blocking (`asyncio.run(self._run_forever())`) — must be launched in its own daemon thread; `_run_forever()` has built-in websocket reconnect.
- With `raw_data=False` (default) the handler receives a **`TradeUpdate` pydantic model**: `.event`, `.order`, `.timestamp`, `.price`, `.qty`, `.position_qty`. `order` is an `Order` model — normalize with `order.model_dump()` (pydantic v2) and fall back to `.dict()` / `dict(order)`.
- Install: `pip install alpaca-py` in the Fib Station venv (Windows: `.venv/Scripts/python.exe -m pip install alpaca-py`).
- **Broadcast pattern** (Fib Station): wrap in an adapter that emits a `BrokerEvent` per update → `on_event` callback routes to the hermes-trading profile (AccountWebSocketHub port 5001 + OverseerOrchestrator inbox); `on_fill` callback routes to the CF-harness alpaca agent via `AlpacaThinkHarness.notify_fill()` (injects into the harness's `_recent_events` buffer so its next reasoning tick sees the fill immediately). Module: `bridge/streams/alpaca_trade_stream.py`, wired in `windows_fib_station_server.py::_create_stream_supervisor` as `_ALPACA_TRADE_STREAM` / `_ALPACA2_TRADE_STREAM` (start on boot, stop on shutdown).
- Dual desk: `_ALPACA_TRADE_STREAM` = `ALPACA_API_KEY`/`ALPACA_SECRET_KEY` (hermes-trading); `_ALPACA2_TRADE_STREAM` = `ALPACA_LIVE_DATA_API_KEY`/`ALPACA_LIVE_DATA_SECRET_KEY` (hermes-trading-2 / alpaca-2 desk).

## Unified MultiBrokerStream Class

The module at `scripts/multi_broker_stream.py` provides:

```python
from multi_broker_stream import MultiBrokerStream, AlpacaDataStreamer, TradierDataStreamer

def on_data(data):
    print(f"[{data['broker']}] {data['symbol']} {data['type']} {data['price']}")

stream = MultiBrokerStream(on_data)
stream.start_alpaca(api_key, secret_key, feed='iex', symbols=['AAPL', 'NVDA'])
stream.start_tradier(token, symbols=['QQQ', 'SPY'])
# Moomoo already handles L2 via moomoo_level2.py
```

## Verification

Run a quick verification:
```python
from alpaca.data.live import StockDataStream
print("Alpaca StockDataStream: OK")
import sseclient
print("sseclient: OK")
```

## MCP Server Integration

Both Tradier and Moomoo now have dedicated MCP servers installable via `uv tool install`:

| Broker | MCP Server | Install | Config Key |
|--------|-----------|---------|-----------|
| Tradier | `lyzetam/mcp-tradier` | `git clone + uv tool install .` | `uvx mcp-tradier` with `TRADIER_TOKEN` |
| Moomoo | `Litash/moomoo-api-mcp` | `uv tool install moomoo-api-mcp` | `uvx moomoo-api-mcp` with `MOOMOO_OPEND_HOST` |

Add to all 6 Hermes profiles (default + 5 trading profiles) via Python YAML manipulation — see `trading/tradier-api` and `trading/moomooapi` skills for exact YAML blocks.

## Reference Files
- `references/tradier-sse-streaming.md` — Tradier SSE streaming details and examples
- `scripts/multi_broker_stream.py` — Full unified streaming module (334 lines)
- `scripts/tradier_mcp_bridge.py` — DEPRECATED: replaced by `uvx mcp-tradier`
