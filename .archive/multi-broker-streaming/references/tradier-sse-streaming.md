# Tradier SSE Streaming

**Endpoint:** `https://stream.tradier.com/v1/markets/events`

Server-Sent Events (SSE) — simpler and lower-latency than the legacy WebSocket.

## Parameters

| Param | Required | Description |
|-------|----------|-------------|
| `token` | Yes | Bearer token — passed as URL param `?token=...` |
| `symbols` | Yes | Comma-separated symbols |
| `events` | Yes | Comma-separated: `trade,quote,timesale` |

## Events

| Event | Contains |
|-------|----------|
| `trade` | Last trade price, size, exchange, timestamp |
| `quote` | Bid, ask, bid_size, ask_size, last, change_percentage, volume |
| `timesale` | Minute-aggregated OHLC |

## Example Response

```
event: quote
data: {"symbol":"QQQ","bid":495.12,"ask":495.14,"bid_size":12,"ask_size":8,"last":495.13,"change_percentage":0.34,"volume":12543200,"timestamp":"2026-07-05T21:30:00.000Z"}

event: trade
data: {"symbol":"SPY","price":561.42,"size":100,"exchange":"Q","timestamp":"2026-07-05T21:30:01.000Z","condition":"@","sale":"B"}
```

## Python Client

Requires `sseclient-py`:
```bash
pip install sseclient-py
```

```python
import json, requests, sseclient

def stream_tradier(token, symbols, events="trade,quote"):
    url = "https://stream.tradier.com/v1/markets/events"
    params = {"token": token, "symbols": symbols, "events": events}
    resp = requests.get(url, params=params, headers={"Accept": "text/event-stream"}, stream=True, timeout=30)
    client = sseclient.SSEClient(resp)
    for event in client.events():
        if event.data:
            yield json.loads(event.data)
```

## Fallback: Legacy WebSocket

1. `POST /v1/accounts/VA80592611/sessions/create` with Bearer token → sessionId
2. Connect `wss://ws.tradier.com/v1/streaming?token=$TOKEN`
3. Send `{"symbols":["QQQ","SPY"],"sessionid":"...","line":true}`

## Rate Limits

- Not rate-limited for 10-20 symbols
- Reconnect on disconnect with exponential backoff (1s, 2s, 4s, max 30s)
