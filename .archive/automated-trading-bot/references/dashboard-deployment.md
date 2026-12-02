# Dashboard Deployment & Logging

## Files
| File | Purpose |
|------|---------|
| `C:\Users\germi\Hermes Trading Dashboard.html` | Frontend HTML — chat, charts, TTS/STT, scanner, trade log |
| `C:\Users\germi\AppData\Local\hermes\scripts\dashboard-server.py` | Backend Python server — HTTP on port 8765 |
| `C:\Users\germi\AppData\Local\hermes\logs\dashboard-chat.ndjson` | Chat log (user messages + agent responses) |
| `C:\Users\germi\AppData\Local\hermes\logs\dashboard-trades.ndjson` | Trade log (buy/sell/order commands) |

## Deploy
```bash
python3 /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py
```
Open `http://localhost:8765` in a browser.

## API Reference

### `GET /api/logs?type=chat&limit=200`
Returns NDJSON chat entries reversed (newest first):
```json
{
  "type": "chat",
  "count": 50,
  "entries": [
    {"role": "user", "message": "buy 100 QQQ", "response": "✅ filled...", "source": "dashboard", "_timestamp": "2026-06-05T23:45:00"},
    {"role": "assistant", "message": "", "response": "...", "_timestamp": "2026-06-05T23:45:01"}
  ]
}
```

### `GET /api/logs?type=trades&limit=100`
Returns trade log entries:
```json
{
  "type": "trades",
  "count": 5,
  "entries": [
    {"action": "buy", "details": "buy 100 QQQ at market", "status": "executed", "_timestamp": "2026-06-05T23:45:00"}
  ]
}
```

### `POST /api/chat`
Body: `{"message": "your command here"}`
Response: `{"response": "...", "message": "your command here"}`

Chat commands are forwarded to the Hermes CLI agent via subprocess. Messages containing "buy", "sell", "trade", "order", or "position" are also logged to the trade log.

## NDJSON Format
Both logs use NDJSON (Newline-Delimited JSON) — one JSON object per line:
```json
{"role":"user","message":"hello","response":"hi","source":"dashboard","_timestamp":"2026-06-05T23:45:00"}
{"role":"assistant","message":"","response":"hi","_timestamp":"2026-06-05T23:45:01"}
```
Parse with:
```bash
# Tail last 10 entries
tail -10 /c/Users/germi/AppData/Local/hermes/logs/dashboard-chat.ndjson

# Count trades
grep -c '"action"' /c/Users/germi/AppData/Local/hermes/logs/dashboard-trades.ndjson

# Get recent trades
tail -20 /c/Users/germi/AppData/Local/hermes/logs/dashboard-trades.ndjson | python3 -m json.tool --slurp
```

## Verification
1. Start server: `python3 dashboard-server.py`
2. Open browser to `localhost:8765`
3. Type a command in chat → verify response appears
4. Check logs: `tail /logs/dashboard-chat.ndjson` → see entry
5. Trade command automatically logs to `dashboard-trades.ndjson`