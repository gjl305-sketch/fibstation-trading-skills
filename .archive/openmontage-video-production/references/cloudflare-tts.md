# Cloudflare Workers AI TTS for OpenMontage

Use Cloudflare Workers AI for free text-to-speech via the `inworld/tts-2` model. No API key needed beyond the Cloudflare token and account ID.

## Prerequisites

- `CLOUDFLARE_API_TOKEN` — from Hermes `.env` (`C:\Users\germi\AppData\Local\hermes\.env`)
- `CLOUDFLARE_ACCOUNT_ID` — from Hermes `.env`
- Both set in the OpenMontage `.env`

## API Format

**Endpoint:** `POST https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run`

**Headers:**
```
Authorization: Bearer {token}
Content-Type: application/json
```

**Request body (inworld/tts-2 model):**
```json
{
  "model": "inworld/tts-2",
  "input": {
    "output_format": "mp3",
    "temperature": 1,
    "text": "Text to synthesize (max 2000 chars)",
    "timestamp_type": "none",
    "voice_id": "Dennis"
  }
}
```

**Response:** Returns a JSON object with `result.result.audio` — a signed R2 URL to download the MP3:

```json
{
  "result": {
    "state": "Completed",
    "result": {
      "audio": "https://ai-gateway-outputs...r2.cloudflarestorage.com/..."
    }
  }
}
```

The audio URL is valid for 24 hours. Download it immediately.

**Python download pattern:**
```python
import json, urllib.request

CF_TOKEN = os.environ["CLOUDFLARE_API_TOKEN"]
CF_ACCT = os.environ["CLOUDFLARE_ACCOUNT_ID"]
API = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/ai/run"
HEADERS = {"Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json"}

payload = {
    "model": "inworld/tts-2",
    "input": {
        "output_format": "mp3",
        "temperature": 1,
        "text": text_to_speak,
        "timestamp_type": "none",
        "voice_id": "Dennis",
    }
}
req = urllib.request.Request(API, data=json.dumps(payload).encode(), headers=HEADERS, method="POST")
with urllib.request.urlopen(req, timeout=60) as resp:
    data = json.loads(resp.read().decode())
audio_url = data["result"]["result"]["audio"]
urllib.request.urlretrieve(audio_url, "output.mp3")
```

## Available Voices (inworld/tts-2)

The model has ~80 voices. Useful ones for character dialogue:

| Voice | Character |
|-------|-----------|
| `Dennis` | Grounded, dry, authoritative — good for sober/straight-man roles |
| `Ethan` | Younger, energetic — good for high/spiraling friend roles |
| `James` | Warm, casual — good for dialogue |
| `Abby` / `Evelyn` | Female, professional |
| `Trevor` / `Blake` | Deeper male voices |
| `Pixie` | High-energy, playful |
| `Hades` | Deep, dramatic — good for conspiracy reveals |

## Character Dialogue Workflow

For videos with two characters:

1. Assign one voice to each character (e.g. Driver = `Dennis`, Passenger = `Ethan`)
2. Generate separate TTS files for each dialogue line by its start timestamp
3. Name them: `{number}_{character}_{timestamp}s.mp3` for easy sorting
4. Composite onto the video using FFmpeg `adelay` + `amix` (see [ffmpeg-audio-composite.md](ffmpeg-audio-composite.md))

## Other CF Workers AI Audio Models

| Model | Purpose | Status |
|-------|---------|--------|
| `inworld/tts-2` | TTS — 80 voices, expressive, 2000 char limit | ✅ Works |
| `minimax/speech-2.8-hd` | TTS — HD quality, fewer voices | ⚠️ Voice IDs differ from inworld |
| `minimax/music-2.6` | Music generation | ⏳ Slow — may timeout (120s+) |

## Limitations

- 2000 character max per request (inworld/tts-2)
- Audio quality: good for dialogue, adequate for narration
- No voice cloning, no SSML support
- Model is experimental — latency varies
- CF API token needs Workers AI permissions
