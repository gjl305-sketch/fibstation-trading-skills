# Cloudflare Workers AI TTS — Voice IDs & Pipeline Examples

## inworld/tts-2 Voice IDs

Full list (95 voices):

`Loretta, Darlene, Marlene, Hank, Evelyn, Celeste, Pippa, Tessa, Liam, Callum, Hamish, Abby, Graham, Rupert, Mortimer, Snik, Anjali, Saanvi, Arjun, Claire, Oliver, Simon, Elliot, James, Serena, Gareth, Vinny, Lauren, Jessica, Ethan, Tyler, Jason, Chloe, Veronica, Victoria, Miranda, Sebastian, Victor, Malcolm, Nate, Brian, Amina, Kelsey, Derek, Evan, Kayla, Jake, Grant, Tristan, Nadia, Selene, Marcus, Riley, Damon, Cedric, Mia, Naomi, Jonah, Levi, Avery, Brandon, Conrad, Bianca, Lucian, Trevor, Alex, Ashley, Craig, Deborah, Dennis, Edward, Elizabeth, Hades, Julia, Pixie, Mark, Olivia, Priya, Ronald, Sarah, Shaun, Theodore, Timothy, Wendy, Dominus, Hana, Clive, Carter, Blake, Luna, Reed, Duncan, Felix, Eleanor, Sophie`

### Character-type Recommendations

| Use Case | Voice IDs |
|----------|-----------|
| Sober / grounded male | `Dennis`, `James`, `Edward`, `Clive`, `Simon`, `Graham` |
| Young / casual male | `Ethan`, `Tristan`, `Liam`, `Oliver`, `Jake`, `Trevor`, `Alex`, `Levi` |
| High / spiraling male | `Tristan`, `Ethan`, `Felix`, `Riley` (youthful, excitable) |
| Professional female | `Claire`, `Serena`, `Victoria`, `Priya`, `Nadia` |
| Warm / friendly female | `Evelyn`, `Mia`, `Naomi`, `Sophie`, `Tessa` |
| Distinctive / character | `Mortimer`, `Hades`, `Pixie`, `Dominus`, `Luna`, `Reed` |

### Natural Language Steering

Wrap steering tags inline in text:

```
[speak with excitement] I'm really excited!
[whisper] This is our little secret...
[say sadly] It's over...
[shout] LISTEN TO ME!
[laugh] Haha, you got me!
```

Works in any voice. The model interprets the style tag and adjusts delivery accordingly.

## Full Python Pipeline Example

The complete workflow for adding TTS to a HyperFrames-rendered video:

```python
import json, os, subprocess, urllib.request

CF_TOKEN = "cfut_your_token"
CF_ACCT = "your_account_id"
API = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/ai/run"
HEADERS = {"Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json"}

def generate_tts(text, voice_id, output_path):
    """Generate TTS, download MP3, return duration in seconds"""
    payload = {
        "model": "inworld/tts-2",
        "input": {
            "output_format": "mp3", "temperature": 1,
            "text": text, "timestamp_type": "none", "voice_id": voice_id,
        }
    }
    req = urllib.request.Request(API, data=json.dumps(payload).encode(), headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode())
    audio_url = data["result"]["result"]["audio"]
    urllib.request.urlretrieve(audio_url, output_path)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", output_path],
                      capture_output=True, text=True, timeout=10)
    for line in r.stdout.splitlines():
        if line.startswith("duration="):
            return float(line.split("=")[1])
    return 2.0

# Batch generate all dialogue
DIALOGUE = [
    (5.2, "Hey, you good?", "Dennis"),          # (start_time, text, voice_id)
    (5.8, "Yo, check this out", "Ethan"),
    (22.2, "That's not how it works", "Dennis"),
]
for start, text, voice in DIALOGUE:
    path = f"audio/{start:.0f}s_{voice}.mp3"
    dur = generate_tts(text, voice, path)
    print(f"  {path}: {dur:.1f}s")
```

## FFmpeg Multi-Track Composite Pattern

After generating all TTS files and rendering the video, composite them with FFmpeg's adelays + amix:

```python
import subprocess

entries = [
    (5.2, "audio/01_driver.mp3"),
    (5.8, "audio/02_passenger.mp3"),
    # ...
]
music = "audio/background_music.mp3"

filters = []
audio_labels = []
for i, (start, file) in enumerate(entries):
    delay_ms = int(start * 1000)
    label = f"t{i}"
    audio_labels.append(f"[{label}_d]")
    filters.append(f"[{i+1}:a]adelay={delay_ms}|{delay_ms},apad[{label}_d]")

if os.path.exists(music):
    music_idx = len(entries) + 1
    filters.append(f"[{music_idx}:a]volume=0.15,aloop=loop=-1:size=0[music]")
    audio_labels.append("[music]")

mix = "".join(audio_labels)
filters.append(f"{mix}amix=inputs={len(audio_labels)}:duration=first:dropout_transition=2[aout]")

cmd = ["ffmpeg", "-y",
    "-i", "renders/video.mp4",
    *[item for e in entries for item in ("-i", e[1])],
    *(["-i", music] if os.path.exists(music) else []),
    "-filter_complex", ";".join(filters),
    "-map", "0:v", "-map", "[aout]",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
    "-c:a", "aac", "-b:a", "192k", "-shortest",
    "renders/final-audio.mp4",
]
subprocess.run(cmd)
```

## Pixabay Music Search (Alternative Background Music)

If CF's `minimax/music-2.6` is too slow, use Pixabay's free music API:

```python
import urllib.request, urllib.parse, json

key = "your_pixabay_api_key"
params = urllib.parse.urlencode({
    'key': key,
    'q': 'lo-fi hip hop chill background',
    'min_duration': 60,
    'max_duration': 120,
})
url = f"https://pixabay.com/api/videos/?{params}"

# NOTE: Pixabay's audio API (/api/audio/) may return 403 on free tier.
# Use videos API and extract audio from the first result, or use
# OpenMontage's built-in pixabay_music tool which handles this.
```

## Key Pitfalls

- **Nested `input` object required** — flat fields fail silently on TTS models
- **`minimax/speech-2.8-hd` uses `format` not `output_format`** — different field names than inworld/tts-2
- **`minimax/music-2.6` can hang 2+ minutes** — set 180s+ timeout, or use Pixabay as fallback
- **FFmpeg `-c:v copy` fails with filtergraph** — must re-encode with `-c:v libx264` when using audio filters
- **`-shortest` is required** — otherwise FFmpeg waits for the longest input (e.g. looped music)