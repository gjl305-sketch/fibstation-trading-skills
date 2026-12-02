# MEDIA: Syntax Delivery Pattern - 2026-06-22

## Summary
Successfully delivered both text and voice alerts to Telegram using `hermes send` with `MEDIA:` syntax in a cron job context.

## Command Pattern (Working)

```bash
# Send text with embedded voice
hermes send --to telegram "Alert text here. MEDIA:/path/to/voice.mp3"

# Send voice only (no text needed)
hermes send --to telegram "MEDIA:/path/to/voice.mp3"
```

## Key Findings

1. **`MEDIA:` syntax works** - Audio files embed successfully as native attachments within the message body
2. **`--file` does NOT work for audio** - Returns error "is not a text file" because it reads as UTF-8
3. **Timeout but still delivers** - Foreground timeout at 60s, but both messages delivered successfully in background:
   - Text: delivered after ~195s (status showed "exited" with "sent")
   - Voice: delivered after ~117s

## Path Format Note
- Use forward slashes or Windows-style paths — both work
- Example: `C:/Users/germi/.../tts_20260622_073529.mp3` or `C:\Users\germi\...\tts_20260622_073529.mp3`

## When to Use This vs Bot API

**Use `hermes send` with `MEDIA:` when:**
- Cron job with auto-delivery configured
- Reliability is acceptable (message may take 1-3 minutes)

**Use direct Bot API when:**
- Need guaranteed fast delivery (<30s)
- Running without Hermes gateway available
- Message must arrive at exact time