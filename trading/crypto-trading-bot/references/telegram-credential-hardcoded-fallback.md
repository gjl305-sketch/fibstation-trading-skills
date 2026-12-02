# Telegram Credential Discovery for Cron Scripts

## Problem
The `cron-scripting-patterns` skill documents that Telegram credentials live in `.env` files. However, some cron scripts (especially older ones) have credentials **hardcoded** because the `.env` discovery wasn't reliable at the time they were written.

## Credential Sources (Priority Order)

1. **Environment variables** (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`) — rarely set in cron context
2. **`.env` files** — two locations:
   - Default: `C:\Users\germi\AppData\Local\hermes\.env`
   - Trading: `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\.env`
3. **Hardcoded in scripts** — some scripts have the token/chat_id directly in source code

## Known Hardcoded Locations

| Script | Bot Token | Chat ID |
|--------|-----------|---------|
| `_tg_send_crypto_momentum.py` | `8682442031:AAFK...` | `8219703246` |

## Discovery Pattern

When config.yaml and env vars fail:

```bash
# Search for hardcoded tokens across all scripts
grep -rl "8682442031\|8667536201" /c/Users/germi/AppData/Local/hermes/scripts/*.py 2>/dev/null | head -5

# Or search for Telegram Bot API patterns
grep -rl "api.telegram.org/bot" /c/Users/germi/AppData/Local/hermes/scripts/*.py 2>/dev/null | head -5
```

## Known Bot Tokens

| Token Prefix | Profile | Chat ID |
|-------------|---------|---------|
| `8682442031:AAFK...` | hermes-trading | `8219703246` |
| `8667536201:AAHg...` | default | `8219703246` |

## Voice Delivery via Telegram Bot API

`hermes send --file` is text-only (UTF-8). For voice audio, use direct Telegram Bot API:

```python
# sendVoice endpoint — shows as voice bubble in Telegram
import os, urllib.request, ssl, json

tg_bot = '8682442031:AAFK...'  # from hardcoded or .env
tg_chat = '8219703246'
voice_path = r"C:\Users\germi\AppData\Local\hermes\audio_cache\tts_YYYYMMDD_HHMMSS.mp3"

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
with open(voice_path, "rb") as f:
    voice_data = f.read()

body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
    f"{tg_chat}\r\n"
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="voice"; filename="alert.mp3"\r\n'
    f"Content-Type: audio/mpeg\r\n\r\n"
).encode() + voice_data + f"\r\n--{boundary}--\r\n".encode()

url = f"https://api.telegram.org/bot{tg_bot}/sendVoice"
req = urllib.request.Request(url, data=body, method="POST")
req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
    print(f"Voice sent: {json.loads(resp.read()).get('ok', False)}")
```

**Key:** `sendVoice` = voice bubble, `sendAudio` = music attachment. Use `sendVoice` for alerts.
