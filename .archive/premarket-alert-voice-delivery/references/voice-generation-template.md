# Voice Generation Template

## `cron-voice-deliver.py` Pattern

```python
#!/usr/bin/env python
"""Generate edge-tts voice for cron alerts."""

import asyncio
import edge_tts
import sys

VOICE = "en-US-AriaNeural"  # Aria Neural — clear, professional
RATE = "+0%"                # Normal speed
VOLUME = "+0%"

def generate_voice(text: str, output_path: str):
    """Generate MP3 via edge-tts."""
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE, volume=VOLUME)
    asyncio.run(communicate.save(output_path))

if __name__ == "__main__":
    # Concise alert script for voice
    alert_text = sys.argv[1] if len(sys.argv) > 1 else \
        "Alert! Found quality setups. Check Telegram for details."
    
    import time
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output = f"C:\\Users\\germi\\AppData\\Local\\hermes\\audio_cache\\tts_{timestamp}.mp3"
    
    generate_voice(alert_text, output)
    print(f"MEDIA:{output}")  # stdout for hermes send capture
```

## Voice Script Template (Concise)

```
"Alert! Found [N] quality setups. 
[Symbol] at [price], [float] float, [vol] volume. 
Entry [price], stop [stop], target [target]. 
Be fast, be decisive."
```

**Rules:**
- Max ~30 seconds audio (Telegram voice limit ~1 min)
- Only top 3 setups in voice; full list in text
- Prices spoken naturally: "ten dollars six cents" not "$10.06"
- Float: "four hundred forty three K" or "one point five million"
- Volume: "fifty eight x" or "thirty nine x"

## Integration with `hermes send`

```bash
# Generate voice
VOICE_FILE=$(python cron-voice-deliver.py "Alert! Found 3 quality setups. VEEE at ten dollars six cents, four forty three K float, fifty eight x volume. Entry ten dollars six cents, stop nine seventy one, target ten eighty six. Be fast, be decisive." | grep MEDIA: | cut -d: -f2)

# Send text + voice
hermes send --to telegram "🔥 **LIVE MOMENTUM ALERT**\n\nFull alert text here...\n\nMEDIA:$VOICE_FILE"
```

## Verified Working (2026-07-13)

- `text_to_speech` tool (edge-tts Aria Neural) → MP3
- `hermes send --to telegram "text MEDIA:path"` → delivers both
- Chat ID: 8219703246 (@windowhermes_bot)
- Single call = text bubble + voice message