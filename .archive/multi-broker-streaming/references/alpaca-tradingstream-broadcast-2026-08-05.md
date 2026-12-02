# Alpaca TradingStream account broadcast — implementation notes (2026-08-05)

Wired the official `alpaca.trading.stream.TradingStream` into Fib Station to
broadcast real-time `trade_updates` to the two dedicated alpaca agents:
hermes-trading (Hermes profile) and the server-side CF-harness alpaca agent.

## Why a second stream module

Fib Station already had `bridge/streams/alpaca.py` `AlpacaAccountStreamAdapter`
(raw `websockets` + hand-written `{"action":"auth",...}` frames). The user asked
for the official SDK pattern (`TradingStream`) — fewer hand-rolled protocol
frames, built-in reconnect in `_run_forever()`.

## New module

`bridge/streams/alpaca_trade_stream.py` — `TradingStreamAccountAdapter`:

- `start()` → daemon thread runs `asyncio.run(self._run_async(...))`
- `_run_async` builds `TradingStream(api_key, secret_key, paper=...)`,
  `subscribe_trade_updates(self._make_handler(tm_module))`, then
  `await trading_stream._run_forever()` (the SDK's own reconnect loop).
- Handler signature: `async def handler(raw_update: TradeUpdate)`. With
  `raw_data=False` (default) the SDK passes a **pydantic model**, not raw JSON:
  - `raw_update.event` (TradeEvent enum / str)
  - `raw_update.order` → `Order` model → `order.model_dump()` (pydantic v2);
    fall back `.dict()` / `dict(order)` for older pydantic
  - `raw_update.timestamp` (datetime), `.price`, `.qty`, `.position_qty`
- Normalizes to `BrokerEvent` (bridge/contracts.py) with event-type map:
  `fill`, `partial_fill`, `canceled→cancelled`, `rejected`, everything else →
  `order_update`.
- Calls `on_event(broker_event)` for every update (→ hermes-trading agent via
  `_record_broker_event` → AccountWebSocketHub + OverseerOrchestrator).
- Calls `on_fill(broker_event)` for fill/partial_fill only (→ CF-harness agent).

## Fib Station wiring (`windows_fib_station_server.py`)

In `_create_stream_supervisor`, after the existing `_create_account_events`:

```python
_ALPACA_TRADE_STREAM = None
_ALPACA2_TRADE_STREAM = None
try:
    ak, sk = _alpaca_key_pair(env)          # ALPACA_API_KEY / ALPACA_SECRET_KEY
    if ak and sk:
        _ALPACA_TRADE_STREAM = TradingStreamAccountAdapter(
            ak, sk,
            on_event=lambda e: _record_broker_event(e, bridge),
            on_fill=lambda e: _notify_alpaca_harness(e),
            profile_id="hermes-trading", broker="alpaca", paper=True)
        _ALPACA_TRADE_STREAM.start()
except Exception as exc:
    print(f"[alpaca-trade-stream] startup failed: {exc}", file=sys.stderr)
# alpaca-2 variant: ALPACA_LIVE_DATA_API_KEY / ALPACA_LIVE_DATA_SECRET_KEY
#   profile_id="hermes-trading-2", broker="alpaca-2", paper=account2_paper
```

Add module-level globals near line ~205 (`_ALPACA_TRADE_STREAM = None`,
`_ALPACA2_TRADE_STREAM = None`) so shutdown can stop them in the `finally`
block of `run()`.

## Harness notification

`bridge/streams/alpaca_harness.py` `AlpacaThinkHarness` got:
- `_recent_events: list[dict]` (max 12) + `_events_lock`
- `notify_fill(event)` — normalizes `{ts,event,symbol,side,qty,price}`, appends
  to buffer, logs `alpaca_harness_fill`
- `_reason()` appends `RECENT TRADE EVENTS (N):` block to the system prompt from
  the last 6 events, so the next OpenRouter/CF reasoning tick sees fills without
  waiting for the 30s telemetry poll.

Fib Station helper:
```python
def _notify_alpaca_harness(event) -> None:
    harness = alpaca_harness_client
    if harness is None or not hasattr(harness, "notify_fill"):
        return
    harness.notify_fill(event)
```

## Verification

```bash
# venv has the SDK
.venv/Scripts/python.exe -c "from alpaca.trading.stream import TradingStream; print('ok')"
# Fib Station streams status shows account live (reconnect_count 0, no error)
curl -s http://127.0.0.1:5000/api/streams/status | python -m json.tool
# After a fill, harness log shows alpaca_harness_fill and /api/streams/status
# account last_event_at advances.
```

## Pitfalls

- `TradingStream.run()` is **blocking** (asyncio.run). Never call it on the
  server thread — spawn a daemon thread.
- The handler must be `async`. Passing a sync callable raises
  `_ensure_coroutine` rejection at subscribe time.
- `subscribe_trade_updates` sets `self._trade_updates_handler`; calling it after
  `run()` would need `asyncio.run_coroutine_threadsafe` — subscribe BEFORE run.
- The `AccountWebSocketHub` only accepts channels `alpaca:account` /
  `alpaca-2:account` — use broker ids exactly `"alpaca"` / `"alpaca-2"`.
- `BrokerEvent.__post_init__` validates broker in `{"alpaca","moomoo","alpaca-2"}`
  and profile in the topology registry — wrong profile/broker string raises
  ValueError, caught in the handler and logged as `_last_error`.
