# Python urllib Combined Text + Voice Telegram Delivery (Cron-Safe Pattern)

> Session: 2026-07-06 04:53 CT
> Confirmed working: Python urllib `sendMessage` + `sendAudio` from cron context.

## Why Python urllib Over curl

| Factor | curl (-F multipart) | Python urllib |
|--------|---------------------|---------------|
| UTF-8/emoji handling | Breaks on MSYS inline | Native — no encoding issues |
| sendAudio multipart | Works (ASCII title only) | Works — no ASCII constraint |
| Combined text+voice | Two separate curl calls | Single script execution |
| MSYS path issues | --data-binary @file may fail | Windows paths work natively |

## Full Working Script

```python
import json, urllib.request, os, http.client

BOT_TOKEN = "REPLACE_WITH_TELEGRAM_BOT_TOKEN"
CHAT_ID = "8219703246"
AUDIO_PATH = "C:\\Users\\germi\\AppData\\Local\\hermes\\cache\\audio\\tts_xxx.mp3"

# Step 1: Send text (JSON)
text_payload = {"chat_id": CHAT_ID, "text": alert_text, "parse_mode": "HTML"}
req = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
    data=json.dumps(text_payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)
resp = urllib.request.urlopen(req, timeout=15)
result = json.loads(resp.read().decode())
assert result.get("ok") is True

# Step 2: Send voice (multipart sendAudio)
boundary = "----FormBoundary7MA4YWxkTrZu0gW"
body = b""
body += f"--{boundary}\r\n".encode()
body += b'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
body += f"{CHAT_ID}\r\n".encode()
body += f"--{boundary}\r\n".encode()
body += b'Content-Disposition: form-data; name="audio"; filename="alert.mp3"\r\n'
body += b"Content-Type: audio/mpeg\r\n\r\n"
with open(AUDIO_PATH, "rb") as f:
    body += f.read()
body += b"\r\n"
body += f"--{boundary}--\r\n".encode()

conn = http.client.HTTPSConnection("api.telegram.org")
conn.request("POST", f"/bot{BOT_TOKEN}/sendAudio",
    body=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
resp = conn.getresponse()
result = json.loads(resp.read().decode())
assert result.get("ok") is True
```

## Key Points
- **sendAudio** for MP3 (not sendVoice, which needs OGG)
- Timeout 15s worked — both delivered in <5s
- No MCP dependency, no gateway lock contention
- Write the script to disk, run via `terminal()`, delete after

## Pitfalls Confirmed 2026-07-06

### `text_to_speech` output_path resolution
When `text_to_speech` is called with `output_path="/c/Users/germi/..."`, the saved file lands at `C:\c\Users\...` (with a doubled `\c\` prefix), NOT at `C:\Users\...`. The returned `file_path` has a leading backslash that makes it relative from the drive root. **Fix:** After generating audio, search `/c/c/Users/...` if the file is missing from the expected path. Use `C:\\c\\Users\\...` in the Python script's `AUDIO_PATH` variable. Confirmed remediable — `sendAudio` delivered successfully once the correct path was used.

### `write_file` path resolution
When using `write_file(path="/c/Users/germi/...")`, the tool resolves this to `C:\c\Users\...` with a path-mismatch warning. Always use absolute Windows paths (e.g., `C:\Users\...`) or `C:/Users/...` forward-slash syntax to avoid doubled prefixes.
