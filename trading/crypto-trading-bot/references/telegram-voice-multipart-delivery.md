# Telegram Voice Delivery via Multipart Form Data

**Confirmed Working Pattern** (2026-06-23 session) — Use for cron job voice delivery when `text_to_speech` generates MP3 files.

## Why Multipart Form Data?

The initial attempt used base64 encoding in a JSON body:
```python
# THIS FAILS - 400 Bad Request
data = urllib.parse.urlencode({'chat_id': CHAT_ID, 'voice': base64.b64encode(voice_data).decode()}).encode()
```

Telegram's `sendVoice` endpoint expects multipart/form-data, not JSON with base64. The base64 approach hits payload size limits and format expectations.

## Working Implementation

```python
import http.client
import os

TG_TOKEN = 'REPLACE_WITH_TELEGRAM_BOT_TOKEN'
CHAT_ID = '8219703246'

with open('path/to/voice.mp3', 'rb') as f:
    voice_data = f.read()

boundary = '----WebKitFormBoundary' + os.urandom(16).hex()
body = (
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
    f'{CHAT_ID}\r\n'
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="voice"; filename="voice.mp3"\r\n'
    f'Content-Type: audio/mpeg\r\n\r\n'
).encode() + voice_data + (
    f'\r\n--{boundary}--\r\n'
).encode()

headers = {
    'Content-Type': f'multipart/form-data; boundary={boundary}',
    'Content-Length': str(len(body))
}

conn = http.client.HTTPSConnection('api.telegram.org')
conn.request('POST', f'/bot{TG_TOKEN}/sendVoice', body=body, headers=headers)
response = conn.getresponse()
print(f'Voice status: {response.status}')
```

## Key Points

1. **Boundary** must be unique per request (random hex works)
2. **Filename** in Content-Disposition helps Telegram identify the file type
3. **Content-Type: audio/mpeg** for MP3 files
4. **http.client** (stdlib) works reliably — no external deps needed for cron jobs
5. **Text + Voice delivery**: Send text via `sendMessage` first, then voice via `sendVoice` — both in same cron cycle

## Integration with text_to_speech Tool

The Hermes `text_to_speech` tool returns a local file path:
```
MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260623_210457.mp3
```

Extract the file path and read it directly for the multipart upload.

## Cron Job Pattern

```
1. Scan → detect condition requiring voice
2. text_to_speech → get MP3 path
3. Send text alert via sendMessage (simple JSON POST)
4. Send voice via sendVoice (multipart form data)
5. Report both delivered
```

This pattern works reliably in cron mode where `execute_code` is blocked and only stdlib tools are available.