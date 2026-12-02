# Chrome DevTools WebSocket CORS Pitfall

**Added 2026-07-20.** WebSocket connections to Chrome DevTools Protocol require CORS flags.

## Symptom

```
WebSocketBadStatusException: Handshake status 403 Forbidden
Rejected an incoming WebSocket connection from the http://127.0.0.1:9222 origin.
```

## Root Cause

Chrome 90+ blocks WebSocket connections to DevTools Protocol without explicit CORS origin allowance.

## Fix

Launch Chrome with `--remote-allow-origins=*`:

```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" \
  --remote-debugging-port=9222 \
  --remote-allow-origins=* \
  --user-data-dir="C:\Users\germi\AppData\Local\Temp\chrome-debug" \
  --no-sandbox \
  --disable-gpu
```

## Verification

```python
import websocket
ws = websocket.create_connection("ws://127.0.0.1:9222/devtools/browser/...", timeout=10)
print("Connected:", ws.connected)
ws.close()
```
