# Python urllib Telegram Delivery (Cron-Safe)

When `hermes send` times out in cron (gateway lock contention on agent.log),
use direct Telegram Bot API via Python `urllib.request`. This pattern works
every time regardless of gateway state.

## Full Script Template

```python
import os, urllib.request, ssl, json, sys

# --- Credentials (inline, never ${VAR} in MSYS) ---
BOT_TOKEN = "REPLACE_WITH_TELEGRAM_BOT_TOKEN"
CHAT_ID = "8219703246"
API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"

# SSL context (avoid cert issues in cron)
ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

def send_text(text):
    """Send a text message via sendMessage."""
    payload = json.dumps({
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/sendMessage",
        data=payload, method="POST",
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
        result = json.loads(resp.read())
        assert result.get("ok") is True, f"sendMessage failed: {result}"
        return result

def send_audio(mp3_path, caption=""):
    """Send an MP3 file via sendAudio (NOT sendVoice — MP3 is not OGG/OPUS)."""
    boundary = "----FormBoundary7MA4YWxkTrZu0gW"
    body = bytearray()
    
    # chat_id field
    body += f"--{boundary}\r\n".encode()
    body += b'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
    body += f"{CHAT_ID}\r\n".encode()
    
    # caption field (ASCII only — no emoji, no em-dashes)
    if caption:
        body += f"--{boundary}\r\n".encode()
        body += b'Content-Disposition: form-data; name="caption"\r\n\r\n'
        body += f"{caption}\r\n".encode("utf-8")
    
    # audio file
    body += f"--{boundary}\r\n".encode()
    body += b'Content-Disposition: form-data; name="audio"; filename="alert.mp3"\r\n'
    body += b"Content-Type: audio/mpeg\r\n\r\n"
    with open(mp3_path, "rb") as f:
        body += f.read()
    body += b"\r\n"
    
    # close boundary
    body += f"--{boundary}--\r\n".encode()
    
    req = urllib.request.Request(
        f"{API_BASE}/sendAudio",
        data=bytes(body), method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
        result = json.loads(resp.read())
        assert result.get("ok") is True, f"sendAudio failed: {result}"
        return result

# --- Usage ---
if __name__ == "__main__":
    # Send text
    send_text("✅ Alert delivered via Python urllib")
    
    # Send voice (if file exists)
    mp3 = "/c/Users/germi/AppData/Local/hermes/audio_cache/alert.mp3"
    if os.path.exists(mp3):
        send_audio(mp3, caption="Trade alert - see text above")
    
    print("✅ Telegram delivery complete")
```

## Cron Execution Pattern

```bash
# 1. Write script to temp file (via write_file tool or heredoc)
# 2. Execute with terminal()
python /c/Users/germi/AppData/Local/hermes/scripts/_tmp_telegram_send.py
# 3. Clean up
rm /c/Users/germi/AppData/Local/hermes/scripts/_tmp_telegram_send.py
```

## Key Gotchas

1. **Token in URL must be inline** — `f"https://api.telegram.org/bot{TOKEN}/..."` works in Python (no MSYS shell expansion issue). The MSYS `${VAR}` colon bug only affects shell-level curl, not Python string interpolation.

2. **sendAudio, not sendVoice** — `sendVoice` expects OGG/OPUS. `sendAudio` accepts MP3. Using `sendVoice` with MP3 returns 404.

3. **Caption must be ASCII-only** — Non-ASCII in the `caption` field (em-dash `—`, emoji) causes `400: caption must be encoded in UTF-8` in some contexts. Use plain ASCII or omit caption entirely.

4. **SSL verification** — Set `check_hostname=False` and `verify_mode=ssl.CERT_NONE` to avoid cert issues in cron environments.

5. **Timeout** — Use 15s for text, 30s for audio (file upload takes longer).

## Verified Working

- 2026-07-22: Text + voice delivery via this pattern from cron context
- Bot: @windowhermes_bot (token REPLACE_WITH_TELEGRAM_BOT_TOKEN)
- Chat ID: 8219703246
