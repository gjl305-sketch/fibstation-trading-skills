# Telegram Voice Delivery Pattern (Cron)

Session: 2026-06-19 — premarket-alert.py with voice.
Updated: 2026-06-19 — added `requests` library approach (simpler than urllib).

## Setup

1. Scanner (`premarket-alert.py`) produces text output
2. Agent generates voice via `text_to_speech` tool → saves MP3 to `~/AppData/Local/hermes/audio_cache/tts_YYYYMMDD_HHMMSS.mp3`
3. Text is auto-delivered to Telegram by cron (configured via `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram`)
4. Voice is sent manually via Telegram Bot API

## Credentials

- Bot token: `REPLACE_WITH_TELEGRAM_BOT_TOKEN` (hermes-trading profile)
- Chat ID: `8219703246` (from `TELEGRAM_HOME_CHANNEL`)
- Thread ID: `4395` (from `HERMES_CRON_AUTO_DELIVER_THREAD_ID`) — **DO NOT use** in sendVoice/sendAudio calls, causes 400

## What Worked

### sendVoice without thread_id (SUCCESS — 2026-06-19)
```
POST https://api.telegram.org/bot{TOKEN}/sendVoice
Fields: chat_id, voice (multipart)
```
- Shows as a voice message bubble in Telegram (preferred for spoken alerts)
- `message_thread_id` must be omitted — bot lacks access to thread 4395
- Result: message_id 1786, 17-second MP3, delivered successfully

### sendAudio with caption (SUCCESS)
```
POST https://api.telegram.org/bot{TOKEN}/sendAudio
Fields: chat_id, caption, performer, title, audio (multipart)
```
- Shows as a music file attachment (not voice bubble)
- Caption included full alert summary
- performer/title fields optional but make the audio player look cleaner

## Working Script Template — `requests` Library (SIMPLER)

**Recommended approach** — `requests` handles multipart encoding automatically:

```python
#!/usr/bin/env python3
"""Send voice alert to Telegram Bot API using requests library."""
import requests

TELEGRAM_BOT_TOKEN = 'YOUR_BOT_TOKEN'
TELEGRAM_CHAT_ID = 'YOUR_CHAT_ID'

voice_path = r"C:\Users\germi\AppData\Local\hermes\audio_cache\tts_YYYYMMDD_HHMMSS.mp3"
caption = "Alert: summary here"

url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVoice'

with open(voice_path, 'rb') as audio:
    files = {'voice': audio}
    data = {'chat_id': TELEGRAM_CHAT_ID, 'caption': caption}
    response = requests.post(url, data=data, files=files)

print(f'Status: {response.status_code}')
print(response.json())
```

**Why `requests` is better:**
- 10 lines vs 30+ lines for `urllib` boundary encoding
- No manual boundary string construction
- No `ssl` context setup needed
- Same result — voice bubble in Telegram

## Working Script Template — `urllib` (FALLBACK)

Use when `requests` is not installed:

```python
#!/usr/bin/env python3
"""Send voice alert to Telegram Bot API via sendVoice with urllib."""
import os, urllib.request, ssl, json

TG_BOT = "YOUR_BOT_TOKEN"
TG_CHAT = "YOUR_CHAT_ID"

voice_path = r"C:\Users\germi\AppData\Local\hermes\audio_cache\tts_YYYYMMDD_HHMMSS.mp3"
caption = "Alert: summary here"

with open(voice_path, "rb") as f:
    voice_bytes = f.read()

boundary = "----AudioBoundary"
parts = []
# chat_id (required)
parts.append(f"--{boundary}\r\n".encode())
parts.append(b'Content-Disposition: form-data; name="chat_id"\r\n\r\n')
parts.append(f"{TG_CHAT}\r\n".encode())
# caption (optional but recommended)
parts.append(f"--{boundary}\r\n".encode())
parts.append(b'Content-Disposition: form-data; name="caption"\r\n\r\n')
parts.append(f"{caption}\r\n".encode())
# audio file
parts.append(f"--{boundary}\r\n".encode())
parts.append(b'Content-Disposition: form-data; name="voice"; filename="alert.mp3"\r\n')
parts.append(b"Content-Type: audio/mpeg\r\n\r\n")
parts.append(voice_bytes)
parts.append(f"\r\n--{boundary}--\r\n".encode())

body = b"".join(parts)
ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(
    f"https://api.telegram.org/bot{TG_BOT}/sendVoice",
    data=body, method="POST",
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
    result = json.loads(resp.read())
    if result.get("ok"):
        print(f"SUCCESS: Voice sent to Telegram chat {TG_CHAT}")
    else:
        print(f"FAILED: {result}")
```

## Credential Discovery Pattern

When `TELEGRAM_BOT_TOKEN` is not in env vars (common in cron):

```python
import os

token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
chat_id = os.environ.get("TELEGRAM_HOME_CHANNEL", "")

if not token:
    for env_path in (
        os.path.expanduser("~/AppData/Local/hermes/.env"),
        os.path.expanduser("~/AppData/Local/hermes/profiles/hermes-trading/.env"),
    ):
        try:
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("TELEGRAM_BOT_TOKEN=") and not line.startswith("#"):
                        token = line.split("=", 1)[1].strip()
                    elif line.startswith("TELEGRAM_HOME_CHANNEL=") and not line.startswith("#"):
                        chat_id = chat_id or line.split("=", 1)[1].strip()
        except FileNotFoundError:
            continue
        if token:
            break
```

## Pitfalls

1. `sendVoice` + `message_thread_id` → 400 "thread not found" if bot lacks access — omit thread_id
2. `sendVoice` without thread_id → works perfectly, shows as voice bubble
3. `sendAudio` shows as music file attachment, not voice bubble — use `sendVoice` for spoken alerts
4. `hermes send --file` cannot send binary (MP3) — reads as UTF-8 text
5. TTS glob `tts_*.mp3` can pick up unrelated files — use `tts_YYYYMMDD_*.mp3`
6. `rm` blocked in cron — leave temp scripts, they're small
7. `requests` library is available in hermes venv — no extra install needed
8. Old hardcoded tokens in scripts may be expired — always discover from `.env` files

## Session 2026-06-24: Crypto Stop Monitor Voice Delivery Verification

**Context**: Manual execution of `crypto-stop-monitor.py` cron job (`crypto-stop-monitor-1min`, runs `*/1 * * * *` 24/7).

**Voice Alert Test**: Generated voice via `text_to_speech` tool for UNIUSD position (largest giveback at -0.78%, not a real stop hit). Voice file saved to `~/AppData/Local/hermes/audio_cache/tts_20260624_050812.mp3`.

**Delivery Test**: Attempted `hermes send --to telegram "MEDIA:<path>"` — **FAILED** with "Telegram send failed - need valid token".

**Root Cause**: `HERMES_TELEGRAM_TOKEN` and `HERMES_TELEGRAM_CHAT_ID` environment variables are NOT set in the cron environment, and `hermes gateway telegram` requires valid gateway configuration.

**Fix Required**: Configure Telegram via gateway:
```bash
hermes gateway setup
# Select Telegram, enter bot token and chat ID
hermes gateway restart
```

**Note**: The `MEDIA:` prefix pattern works for binary delivery when gateway is configured (verified 2026-06-19). The failure here was due to missing gateway configuration, not the MEDIA: pattern itself.
