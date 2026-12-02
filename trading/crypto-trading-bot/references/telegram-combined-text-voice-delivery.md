# Combined Text + Voice Delivery to Telegram (Session 2026-06-22)

## Pattern: Send Both Text and Voice Alerts in Single Execution

When a scanner produces actionable results that warrant both text and voice delivery to Telegram in a single run.

### Text Delivery (sendMessage API)

```python
import json
import urllib.request

TG_BOT = 'REPLACE_WITH_TELEGRAM_BOT_TOKEN'
TG_CHAT = '8219703246'

text = """...your formatted message..."""

url = f'https://api.telegram.org/bot{TG_BOT}/sendMessage'
data = json.dumps({
    'chat_id': TG_CHAT,
    'text': text,
    'disable_web_page_preview': True,
}, ensure_ascii=False).encode('utf-8')

req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(req, timeout=30) as resp:
    result = json.loads(resp.read())
    if result.get('ok'):
        print("SUCCESS: Text delivered to Telegram")
```

### Voice Delivery (sendVoice API with Multipart Upload)

```python
import os

voice_path = 'C:/Users/germi/AppData/Local/hermes/audio_cache/tts_20260622_164036.mp3'

if os.path.exists(voice_path):
    url = f'https://api.telegram.org/bot{TG_BOT}/sendVoice'
    
    with open(voice_path, 'rb') as f:
        voice_data = f.read()
    
    # Multipart form upload
    boundary = '----WebKitFormBoundary7MA4YWxkTrzuwGJ4'
    body = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
        f'{TG_CHAT}\r\n'
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="voice"; filename="focus_summary.mp3"\r\n'
        f'Content-Type: audio/mpeg\r\n\r\n'
    ).encode() + voice_data + f'\r\n--{boundary}--\r\n'.encode()
    
    req = urllib.request.Request(
        url,
        data=body,
        headers={'Content-Type': f'multipart/form-data; boundary={boundary}'},
    )
    
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read())
        if result.get('ok'):
            print("SUCCESS: Voice delivered to Telegram")
```

### Execution Flow (Session 2026-06-22)

1. Run `last-hour-focus.py` scanner
2. Extract top 3 stock movers: NXTS (+155.9%), EHGO (+125.6%), GETY (+90.1%)
3. Extract top 3 crypto gainers: DEXE (+26.2%), LAB (+24.0%), RAIN (+11.5%)
4. Generate voice summary: "Last hour focus! Top stock movers: [list top 3]. Top crypto: [list top 3]. Focus on momentum plays for the final hour."
5. Send text to Telegram via `sendMessage`
6. Send voice to Telegram via `sendVoice` with multipart form data

### Key Notes

- Use **forward-slash MSYS paths** on Windows (`C:/Users/.../audio_cache/...`)
- Voice file path format: `C:/Users/germi/AppData/Local/hermes/audio_cache/tts_<timestamp>.mp3`
- Multipart boundary must match in body and Content-Type header
- Timeout for voice upload: 60s (larger payload than text)
- Both calls use the same bot token: `REPLACE_WITH_TELEGRAM_BOT_TOKEN`
- Both calls use the same chat ID: `8219703246`

### Verification

After sending, verify success in Telegram. Both text and voice arrive in the same chat, voice appears as an audio message with the filename specified in the upload.