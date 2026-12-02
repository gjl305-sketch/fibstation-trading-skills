# Telegram Credential Discovery for Cron Jobs

## Problem
Cron jobs run without the user's shell environment. `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are **NOT set** as environment variables in the cron context. `HERMES_TELEGRAM_TOKEN` is also **not** exposed. You must read them from `.env` files.

## Credential Locations (Two Profiles, Two Bots)

There are **two different Telegram bots** for two different Hermes profiles:

### Default Profile
```
C:\Users\germi\AppData\Local\hermes\.env
```
Contains:
```
TELEGRAM_BOT_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TELEGRAM_ALLOWED_USERS=8219703246
TELEGRAM_HOME_CHANNEL=8219703246
```

### Hermes-Trading Profile
```
C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\.env
```
Contains:
```
TELEGRAM_BOT_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TELEGRAM_HOME_CHANNEL=8219703246
TELEGRAM_ALLOWED_USERS=8219703246
```

### Key Notes
- **`HERMES_TELEGRAM_TOKEN` does NOT exist** — do not use it
- **`TELEGRAM_CHAT_ID` does NOT exist** — use `TELEGRAM_HOME_CHANNEL` as the chat ID
- Both bots deliver to the same chat (`8219703246`) but are different bot instances
- Which `.env` to read depends on which profile the cron job runs under
- When in doubt, check both locations — the active one will have uncommented values

## Discovery Script Pattern

```python
import os

# 1. Try env vars first (usually NOT set in cron context)
token = os.getenv("TELEGRAM_BOT_TOKEN", "")
chat_id = os.getenv("TELEGRAM_CHAT_ID", "") or os.getenv("TELEGRAM_HOME_CHANNEL", "")

# 2. Fall back to .env files — check both profile locations
if not token:
    env_paths = [
        os.path.expanduser("~/AppData/Local/hermes/.env"),                     # default profile
        os.path.expanduser("~/AppData/Local/hermes/profiles/hermes-trading/.env"),  # trading profile
    ]
    for env_path in env_paths:
        try:
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("TELEGRAM_BOT_TOKEN=") and not line.startswith("#"):
                        token = line.split("=", 1)[1].strip()
                    elif line.startswith("TELEGRAM_HOME_CHANNEL=") and not line.startswith("#"):
                        chat_id = chat_id or line.split("=", 1)[1].strip()
            if token:
                break  # found credentials, stop searching
        except FileNotFoundError:
            continue

# 3. Hardcoded fallback (from previous sessions)
chat_id = chat_id or "8219703246"
```

### Shell Discovery
```bash
# Check default profile
grep -i "TELEGRAM" /c/Users/germi/AppData/Local/hermes/.env

# Check trading profile
grep -i "TELEGRAM" /c/Users/germi/AppData/Local/hermes/profiles/hermes-trading/.env
```

## Sending Voice with Discovered Credentials

When `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` is active, the cron system delivers text automatically. Use this pattern to send only the voice file:

```python
import os, urllib.request, json

# --- credential discovery (see pattern above) ---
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
chat_id = chat_id or "8219703246"

# --- send voice via Telegram Bot API ---
voice_path = os.path.expanduser("~/AppData/Local/hermes/audio_cache/tts_alert.mp3")
boundary = "----VoiceBoundary"
with open(voice_path, "rb") as f:
    voice_bytes = f.read()

body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
    f"{chat_id}\r\n"
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="voice"; filename="alert.mp3"\r\n'
    f"Content-Type: audio/mpeg\r\n\r\n"
).encode() + voice_bytes + f"\r\n--{boundary}--\r\n".encode()

req = urllib.request.Request(
    f"https://api.telegram.org/bot{token}/sendVoice",
    data=body, method="POST",
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=30) as resp:
    print(json.loads(resp.read()))
```

Save this as a real `.py` script in `~/.hermes/scripts/`; do not run it via `python -c` or `execute_code` in cron, as both are blocked.

## Key Insight: Auto-Delivery Makes Manual Send Unnecessary for Text

When `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` is set, the cron system delivers the agent's stdout to Telegram automatically. Manual Telegram API calls for text are **redundant and create duplicates**. Only use manual API calls for:
- **Voice/audio** (binary files can't be auto-delivered)
- **Sending to a different chat** than the auto-delivery target

### Duplicate Message Pitfall (Session 2026-06-14)

**What happened:** Agent ran crypto-stop-monitor, then manually sent the text to Telegram via a temp Python script. The cron system ALSO delivered the same stdout to Telegram. Result: **duplicate messages** in the chat.

**Root cause:** When auto-delivery is active, the cron runner delivers the agent's final response text to Telegram automatically. Any manual Telegram send of the same text is redundant. A second, related session (crypto-movers, 2026-06-14) then tried to send text manually using `HERMES_TELEGRAM_TOKEN`, which is **not** set in cron, and got `HTTP 404`. The text still reaches Telegram because auto-delivery handles it.

**Correct workflow for text+voice alerts:**
1. **Text delivery:** Let auto-delivery handle it — just produce the text report as your final response
2. **Voice delivery:** Generate voice via `text_to_speech`, then send ONLY the voice audio via Telegram Bot API (text already delivered by auto-delivery)
3. **Never re-send the text** to Telegram manually when auto-delivery is active
