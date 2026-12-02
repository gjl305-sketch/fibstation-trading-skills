# Voice Alert System

## Architecture (as of 2026-06-29)

Two parallel voice delivery paths:

### 1. Agent-Driven (text_to_speech tool)
Used by agent-driven cron prompts. The LLM generates voice via `text_to_speech` tool and includes `MEDIA:<path>` in the final response for Telegram delivery.

**Wired into:** market-gapper-breakout-scanner, aggressive-momentum-watch, runner-tracker-1min

### 2. No-Agent Scripts (voice_alert.py)
Used by no_agent=True cron scripts. The scanner script imports `voice_alert.send_voice_alert()` and calls it directly when quality setups found (score 80+).

**Script:** `scripts/voice_alert.py`
- Uses edge-tts for TTS generation (Aria voice, +10% rate)
- Sends to Telegram via multipart/form-data Bot API
- Configurable via env vars: `VOICE_BOT_TOKEN`, `VOICE_CHAT_ID`, `VOICE_ENABLED`
- Falls back gracefully on any failure (try/except pass)

**Wired into:** premarket-alert.py, gap-scanner.py, market-movers-scanner.py

### Voice Triggers (score 80+ only)
- Quality setups found → "Alert! [Symbol] at $X, X% gap, Xx volume"
- Momentum death/reversal → "Momentum death! [Symbol] at $X, exit now"
- New runner entering top 5 → "New runner alert! [Symbol] at $X, up X%"
- No quality setups → SILENT (no voice, minimal text)

### Usage in new scripts
```python
from voice_alert import send_voice_alert
send_voice_alert("Alert! NNBR at $4.15, 50 percent gap, 93 times volume.")
```