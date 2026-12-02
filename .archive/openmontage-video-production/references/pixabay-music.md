# Pixabay Music for OpenMontage

Free, royalty-free background music for videos. No attribution required.

## Prerequisites

Set the API key in OpenMontage `.env`:
```
PIXABAY_API_KEY=your_key_here
```

Get a free key at https://pixabay.com/api/docs/

## Using the OpenMontage `pixabay_music` Tool

The OpenMontage `pixabay_music` tool wraps the Pixabay API. It searches, filters, and downloads in one call:

```python
from tools.tool_registry import registry
registry.discover()
tool = registry._tools.get("pixabay_music")

result = tool.execute({
    "query": "lo-fi hip hop chill dark background",
    "min_duration": 60,
    "max_duration": 120,
    "output_path": "audio/background_music.mp3",
})
```

**Returns:** `{..., "track_title": "...", "artist": "...", "duration_seconds": 114, "format": "mp3", "license": "Pixabay Content License (free, no attribution required)"}`

The tool auto-selects the best matching track. It filters by duration and sorts by relevance.

## Fallback Pattern

If Pixabay fails (403, no results, timeout), copy music from a prior episode:

```bash
cp ../episode-1/audio/background_music.mp3 audio/background_music.mp3
```

## Direct Pixabay API (without OpenMontage tool)

The Pixabay **video API** works (`/api/videos/`) but returns MP4 video files, not audio tracks. The **audio API** (`/api/audio/`) may return 403 Forbidden for some API keys — depends on the key's plan tier.

```bash
# Search for music-related videos (returns MP4 URLs — extract audio with ffmpeg)
curl "https://pixabay.com/api/videos/?key=YOUR_KEY&q=lo-fi+hip+hop&min_duration=60"
```

## Available Tracks

Pixabay has a large library of produced tracks (not raw samples). Search queries that work well:
- `"lo-fi hip hop chill background"` — instrumental beats
- `"dark ambient cinematic"` — moody backgrounds
- `"corporate background music"` — clean, neutral
- `"jazz lounge"` — warm, conversational

## Limitations

- No duration control — you get whatever track matches; loop with FFmpeg `aloop` filter
- Tracks are pre-produced, not generative — you can't customize arrangement
- The audio API may be restricted on free-tier keys (403 Forbidden)
- The OpenMontage tool is the best path since it handles search + filter + download in one call
