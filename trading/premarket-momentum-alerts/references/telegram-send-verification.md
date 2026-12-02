# Telegram Delivery Verification Script Pattern

When sending critical alerts (premarket signals, voice memos) from cron jobs, verify the delivery channel is operational before trusting the send.

## Pattern: Ad-hoc verification via `tempfile` + Python urllib

After the send script runs, create a temporary verification script under `C:\Users\germi\AppData\Local\Temp` with a `hermes-verify-` prefix, run it, then clean it up.

### Verification script template

```python
#!/usr/bin/env python3
"""hermes-verify-<topic>.py — Ad-hoc verification of Telegram delivery channel."""
import json, urllib.request, ssl, os, sys, tempfile

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

BOT = "<token>"   # from .env
CHAT = "<chat>"   # from .env

# Test 1: Bot credentials
req = urllib.request.Request(f"https://api.telegram.org/bot{BOT}/getMe")
with urllib.request.urlopen(req, timeout=10, context=ssl_ctx) as resp:
    data = json.loads(resp.read())
    assert data.get("ok"), f"Auth failed: {data.get('description')}"

# Test 2: sendMessage
payload = json.dumps({"chat_id": CHAT, "text": "Verification test"})
req = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT}/sendMessage",
    data=payload.encode(), method="POST",
    headers={"Content-Type": "application/json"}
)
with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
    data = json.loads(resp.read())
    assert data.get("ok"), f"sendMessage failed: {data.get('description')}"

# Test 3: sendVoice (multipart) — requires edge-tts test audio
import subprocess
audio_path = os.path.join(tempfile.gettempdir(), "hermes-verify-test.mp3")
subprocess.run(
    ["edge-tts", "--voice", "en-US-GuyNeural",
     "--text", "Delivery test.", "--write-media", audio_path],
    timeout=30
)
boundary = "----FormBoundary7MA4YWxkTrZu0gW"
body = bytearray()
body += f"--{boundary}\r\n".encode()
body += b'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
body += f"{CHAT}\r\n".encode()
body += f"--{boundary}\r\n".encode()
body += b'Content-Disposition: form-data; name="voice"; filename="test.mp3"\r\n'
body += b"Content-Type: audio/mpeg\r\n\r\n"
with open(audio_path, "rb") as f:
    body += f.read()
body += b"\r\n" + f"--{boundary}--\r\n".encode()

req = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT}/sendVoice",
    data=bytes(body), method="POST",
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
    data = json.loads(resp.read())
    assert data.get("ok"), f"sendVoice failed: {data.get('description')}"

os.remove(audio_path)
print("✅ Delivery channels operational")
```

### Execution in cron:
```bash
# Write → run → clean up
write_file("C:\\Users\\germi\\AppData\\Local\\Temp\\hermes-verify-<topic>.py", content)
terminal("python C:\\Users\\germi\\AppData\\Local\\Temp\\hermes-verify-<topic>.py")
terminal("rm C:\\Users\\germi\\AppData\\Local\\Temp\\hermes-verify-<topic>.py")
```

### Why `tempfile.gettempdir()` over `/tmp/`:
Avoids the MSYS ↔ Windows path bridging problem (see main skill's "Voice file path bridging" pitfall). `tempfile.gettempdir()` returns `C:\Users\germi\AppData\Local\Temp\` which Python natively understands.

### Known limitation — `getUpdates` 409 Conflict:
Calling `getUpdates` while the gateway's long-poll is active returns HTTP 409 Conflict. This is expected and does NOT indicate delivery failure. Use `sendMessage` response's `"ok": true` as the verification signal instead.