# Voice Report Generator for Fractal Scans

Template script to generate voice summaries for Telegram delivery after fractal scan completion.

```python
#!/usr/bin/env python3
"""Generate voice summary for Telegram delivery from scan results"""

import json
from pathlib import Path
from hermes_tools import text_to_speech

def generate_voice_report(results_file, output_text=None):
    """Generate voice summary from JSON results file"""
    
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    # Format top setups into voice script
    fractal = data.get('fractal_setups', [])
    extreme = data.get('extreme_vol', [])
    
    lines = []
    lines.append("Fractal Options Alert.")
    lines.append(f"Date: {data.get('date', 'today')}")
    lines.append("")
    
    # Top fractal pick
    if fractal:
        score, details = fractal[0]
        lines.append(f"Top Setup: {details['ul']} {details['exp'][:10].replace('-', ' ')} {details['strike']:.0f} {details['typ'][0].upper()}.")
        lines.append(f"Score: {score:.0f}. IV: {details['iv']:.0f} percent. Volume: {details['vol']}. Delta: {details['delta']:.3f}.")
    
    lines.append("")
    
    # Institutional signals
    if extreme:
        lines.append("Institutional activity detected.")
        for _, det in extreme[:3]:
            lines.append(f"{det['ul']} {det['strike']:.0f} {det['typ'][0].upper()} shows {det['vol_oi']:.1f}x volume over open interest ratio.")
    
    voice_text = " ".join(lines)
    
    # Generate voice file
    result = text_to_speech(voice_text)
    return result.get('file_path', '') if result.get('success') else None

# Usage in cron scan scripts:
# if extreme_vol or fractal:
#     voice_path = generate_voice_report('july_fractal_results.json')
#     print(f"VOICE: {voice_path}")
```

## Pattern for Cron Sessions

1. Write scan script via `write_file`
2. Run via `terminal(command="python3 script.py")`
3. If significant findings (fractal setups or extreme vol/OI), generate voice:
   ```python
   from hermes_tools import text_to_speech
   text_to_speech("alert text here")
   # Returns: MEDIA:path/to/audio_cache/tts_timestamp.mp3
   ```
4. Include voice path in report file for downstream processing