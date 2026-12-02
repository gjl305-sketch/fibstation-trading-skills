# edge-tts + Telegram Voice Delivery (OGG Opus, Multipart)

## Pipeline Overview

```
xAI Chat Completion (text) 
    → edge-tts (MP3)
    → ffmpeg (OGG Opus 16kHz mono)
    → Telegram sendVoice (multipart/form-data)
```

## edge-tts Command

```bash
# Generate MP3
edge-tts --voice en-US-AriaNeural --text "Market update..." --write-media output.mp3

# Available voices for trading:
# en-US-AriaNeural (female, professional) — PRIMARY
# en-US-GuyNeural (male, calm) — BACKUP
# en-GB-SoniaNeural (female, British) — ALTERNATIVE
```

## ffmpeg Conversion (Critical for Telegram Voice Bubbles)

```bash
# Convert MP3 → OGG Opus 16kHz mono
ffmpeg -y -i input.mp3 \
  -c:a libopus \
  -b:a 24k \
  -ar 16000 \
  -ac 1 \
  -application voip \
  output.ogg
```

**Critical Parameters**:
- `-c:a libopus` — Opus codec (required for Telegram voice)
- `-b:a 24k` — 24kbps bitrate (good quality/size balance)
- `-ar 16000` — 16kHz sample rate (Telegram expects this)
- `-ac 1` — Mono (voice doesn't need stereo)
- `-application voip` — Optimizes for speech

**Wrong Format = Document Bubble**: Sending MP3 or wrong OGG format results in a file attachment, not a playable voice bubble.

## Telegram sendVoice (Multipart Form Data)

```python
import http.client
import os

def send_voice(voice_path: str, chat_id: str, token: str) -> dict:
    boundary = '----WebKitFormBoundary' + os.urandom(16).hex()
    
    with open(voice_path, 'rb') as f:
        voice_data = f.read()
    
    # Build multipart body
    body = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
        f'{chat_id}\r\n'
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="voice"; filename="voice.ogg"\r\n'
        f'Content-Type: audio/ogg\r\n\r\n'
    ).encode() + voice_data + (
        f'\r\n--{boundary}--\r\n'
    ).encode()
    
    headers = {
        'Content-Type': f'multipart/form-data; boundary={boundary}',
        'Content-Length': str(len(body))
    }
    
    conn = http.client.HTTPSConnection('api.telegram.org')
    conn.request('POST', f'/bot{token}/sendVoice', body=body, headers=headers)
    resp = conn.getresponse()
    return json.loads(resp.read().decode())
```

## Common Mistakes

| Mistake | Result | Fix |
|---------|--------|-----|
| Send MP3 directly | File attachment (no voice bubble) | Convert to OGG Opus |
| Use `audio/mpeg` Content-Type | File attachment | Use `audio/ogg` |
| Skip `-application voip` | Poor speech quality | Add voip flag |
| Use stereo (`-ac 2`) | Larger file, no benefit | Use mono (`-ac 1`) |
| Wrong sample rate (44.1kHz) | Telegram may reject or resample | Use 16kHz (`-ar 16000`) |

## Python Integration (edge-tts library)

```python
import edge_tts
import asyncio

async def synthesize(text: str, output_path: str, voice: str = "en-US-AriaNeural"):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

# Run
asyncio.run(synthesize("Market update...", "output.mp3"))
```

## Voice Optimization for Trading

**Numbers**: "eighty-three fifty-eight" not "83.58"
**Percentages**: "point one one percent" not "0.11%"
**Symbols**: "C-R-N-X" not "crnx"
**Times**: "five forty-seven AM Eastern" not "5:47 ET"

The system prompt (`XAI_VOICE_SYSTEM_PROMPT.md`) handles this via xAI chat completion before TTS.

## File Locations

- Input (MP3): `audio_cache/xai_market_YYYYMMDD_HHMMSS.mp3`
- Output (OGG): `audio_cache/xai_market_YYYYMMDD_HHMMSS.ogg`
- Cleanup: Delete MP3 after OGG conversion

## Reference Scripts

- `scripts/xai_simple_voice_agent.py` — Full pipeline implementation
- `scripts/telegram-voice-multipart-delivery.md` — Telegram multipart details