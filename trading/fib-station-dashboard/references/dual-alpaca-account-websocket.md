# Dual Alpaca account WebSocket fan-out

## Scope

Fib Station terminates both Alpaca Trading API account streams and exposes a
single local WebSocket to desks. This keeps upstream credentials server-side and
avoids duplicating Alpaca's per-account stream connection limit.

## Alpaca upstream contract

For `wss://paper-api.alpaca.markets/stream` or the live equivalent:

1. Send account authentication as:
   `{"action":"auth","key":"<API_KEY>","secret":"<SECRET>"}`.
2. Send:
   `{"action":"listen","data":{"streams":["trade_updates"]}}`.
3. Accept account frames as either JSON text or binary MessagePack. The binary
   account stream differs from Alpaca's market-data text stream.
4. Normalize `trade_updates` into the existing `BrokerEvent` contract before
   publishing or persisting the event.

Do not use the market-data stream's `action: auth` shape interchangeably with the
older account-stream `action: authenticate` / nested `key_id` shape. The account
stream implementation must match the current Alpaca account documentation.

## Fib Station local contract

- Endpoint: `ws://127.0.0.1:5001/api/ws`
- Primary channel: `alpaca:account` (`hermes-trading`)
- Secondary channel: `alpaca-2:account` (`hermes-trading-2`)
- Client subscribe message:
  `{"type":"subscribe","channels":["alpaca:account","alpaca-2:account"]}`
- Server acknowledgment: `{ "type": "ready", "channels": [...] }`, followed
  by `{ "type": "subscribed", "channels": [...] }`.
- Event envelope:
  `{ "type":"account_event", "channel":"alpaca:account", "data": {...} }`

`bridge/account_ws.py` owns the thread-safe hub and WebSocket lifecycle.
`windows_fib_station_server.py::_record_broker_event()` publishes only the two
Alpaca account channels, preserving broker/profile identity in the event data.

## Desk behavior

The Alpaca desk opens one local WebSocket, subscribes to both channels, refreshes
account and positions immediately on account events, and retains a slower REST
reconciliation interval as a recovery path. Reconnect with bounded exponential
backoff; do not reintroduce aggressive account polling as the primary transport.

## Verification

Focused checks:

```bash
python -m py_compile bridge/account_ws.py bridge/streams/alpaca.py scripts/windows_fib_station_server.py
python -m pytest scripts/tests/test_account_ws_unit.py scripts/tests/test_alpaca_account_ws.py scripts/tests/test_stream_health_regressions.py scripts/tests/test_account_event_wake.py -q -o addopts=
```

Live checks after restarting through `scripts/start-fib-station.ps1 -NoBrowser`:

```bash
netstat -ano | grep -E ':5000 |:5001 '
# GET /api/streams/status -> account_websocket.server_ready=true
# WebSocket handshake -> ready + subscribed for both channels
python -m pytest scripts/tests/test_fib_station_endpoints.py -q -o addopts=
```

First identify the verified Fib Station process owner before restarting. Do not
kill unrelated Python or Hermes processes. If a running process predates the
change, a source edit alone cannot activate port 5001; restart through the
canonical launcher and verify both ports and the status payload.
