# Cron `hermes send` Verification — June 30, 2026

## Finding
`hermes send --to telegram:CHAT_ID` **works in cron jobs** when an explicit `chat_id` is provided. This contradicts prior documentation that claimed it always times out.

## Evidence
Session: premarket-alert cron job, June 30 2026, 05:18 AM ET.

```bash
# Both commands returned "sent" in <5s from a cron context:

# Text
$HERMES send --to telegram:8219703246 "📡 PREMARKET ALERT..."
# Output: sent

# Voice (MP3 from text_to_speech tool)
$HERMES send --to telegram:8219703246 "MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260630_041901.mp3"
# Output: sent
```

## Hypothesis
The earlier failures occurred with `--to telegram` (no chat_id), which requires gateway channel discovery. Specifying the explicit `chat_id` bypasses discovery and works reliably.

## Recommendation
In cron, always use `hermes send --to telegram:CHAT_ID` (explicit chat_id) before falling back to direct Bot API. This is faster and simpler than curl/urllib.

## Chat ID Sources
- `grep -r "chat_id" /c/Users/germi/AppData/Local/hermes/profiles/*/cron/jobs.json` — most reliable
- Profile `.env` files under `TELEGRAM_HOME_CHANNEL` or similar
