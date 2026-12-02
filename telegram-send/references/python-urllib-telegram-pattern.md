# Python urllib Telegram Pattern (Verified Working)

## Problem
`hermes send --to telegram` **times out in cron jobs** (30-120s) because it triggers gateway plugin discovery + agent.log lock contention. Direct Bot API via `urllib` is instant (<3s).

## Pattern: Text + Voice (MP3 via sendAudio)

```python
import urllib.request, json

BOT_TOKEN = "REPLACE_WITH_TELEGRAM_BOT_TOKEN"  # @Hermetrading_bot
CHAT_ID = "8219703246"
AUDIO_PATH = "/tmp/premarket_alert.mp3"  # Linux /tmp path works in cron

# 1. Send text (HTML with emoji)
text = """🚨 <b>PREMARKET ALERT</b> - 08:38 AM ET

<b>Found 9 quality setups:</b>

<b>#1 GMM</b> +147% | 197x vol | Float 1.7M | $4.57
<b>#2 JZXN</b> +85% | 789x vol | Float 1.4M | $2.17
<b>#3 SUNE</b> +50% | 22x vol | Float 3.4M | $3.83

⚠️ Verify catalyst before entry
⚠️ Hard stop -3.5% — NEVER widen
⚠️ NO CHASING — be fast and decisive"""

payload = json.dumps(
    {"chat_id": CHAT_ID, "parse_mode": "HTML", "text": text},
    ensure_ascii=False
).encode("utf-8")

req = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
    data=payload,
    headers={"Content-Type": "application/json; charset=utf-8"}
)
with urllib.request.urlopen(req, timeout=15) as resp:
    print("Text:", json.load(resp).get("ok"))

# 2. Send voice (MP3 via sendAudio)
with open(AUDIO_PATH, "rb") as f:
    audio_data = f.read()

boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
CRLF = b"\r\n"

body = b""
body += b"--" + boundary.encode() + CRLF
body += b'Content-Disposition: form-data; name="chat_id"' + CRLF + CRLF
body += CHAT_ID.encode() + CRLF
body += b"--" + boundary.encode() + CRLF
body += b'Content-Disposition: form-data; name="audio"; filename="premarket_alert.mp3"' + CRLF
body += b"Content-Type: audio/mpeg" + CRLF + CRLF
body += audio_data + CRLF
body += b"--" + boundary.encode() + CRLF
body += b'Content-Disposition: form-data; name="title"' + CRLF + CRLF
body += b"Premarket Alert" + CRLF  # ASCII only
body += b"--" + boundary.encode() + CRLF
body += b'Content-Disposition: form-data; name="performer"' + CRLF + CRLF
body += b"Hermes Scanner" + CRLF
body += b"--" + boundary.encode() + b"--" + CRLF

req = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT_TOKEN}/sendAudio",
    data=body,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=30) as resp:
    print("Voice:", json.load(resp).get("ok"))

# Both returned: {"ok": true}
```

## Key Differences from Prior Pattern

- Audio path: `/tmp/premarket_alert.mp3` (Linux-style, works in cron)
- Title field: `"Premarket Alert"` (ASCII only, no em-dash)
- Bot token: `REPLACE_WITH_TELEGRAM_BOT_TOKEN` (@Hermetrading_bot)
- Chat ID: `8219703246`

## Execution in Cron

Save as `send_telegram.py`, run: `python send_telegram.py`
No environment variables needed — credentials embedded.