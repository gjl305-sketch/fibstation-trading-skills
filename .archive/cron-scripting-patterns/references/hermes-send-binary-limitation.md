# hermes send --file Binary File Limitation
# hermes send Binary File Handling

## ~~Issue~~ — Partially Resolved (2026-06-19)

`hermes send --file <path>` still reads files as UTF-8 text — binary files fail with:
```
'utf-8' codec can't decode byte 0xff in position 0: invalid start byte
```

**However, `MEDIA:<path>` syntax DOES work for binary files.** Embed the path in the message text:
```bash
hermes send --to telegram "MEDIA:C:\path\to\audio.mp3"
hermes send --to telegram "Alert text: MEDIA:C:\path\to\audio.mp3"
```

**Verified 2026-06-19:** MP3 voice alert delivered successfully from cron agent context using `MEDIA:` prefix.

## Affected File Types (only for `--file` flag)

- Audio: `.mp3`, `.wav`, `.ogg`, `.m4a`
- Images: `.jpg`, `.png`, `.gif`, `.webp`
- Documents: `.pdf`, `.docx`
- Archives: `.zip`, `.tar.gz`

## Workarounds (Ranked by Reliability)

### 1. `MEDIA:` Prefix (Simplest — Verified Working)

```bash
# Voice alert
hermes send --to telegram "MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_alert.mp3"

# Text + voice
hermes send --to telegram "🚨 Alert: MEDIA:C:\path\to\alert.mp3"
```

### 2. Telegram Bot API Direct (Most Control)

**For voice messages (renders as voice bubble):** Use `sendVoice` endpoint:
```bash
curl -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendVoice" \
  -F chat_id="8219703246" \
  -F voice="@/path/to/alert.mp3"
```
Note: `sendVoice` renders as a voice bubble in Telegram. `sendAudio` renders as a file attachment — use `sendVoice` for alerts that should feel urgent.

**For file attachments (audio as file):** Use `sendDocument` endpoint:
```bash
curl -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendDocument" \
  -F chat_id="8219703246" \
  -F document="@/path/to/alert.mp3" \
  -F caption="Alert text here"
```

**Pitfall:** Caption with emoji characters can cause `Bad Request: strings must be encoded in UTF-8`. If caption fails, omit it and let the voice speak for itself.

### 3. Auto-Delivery (Text Only)

For `no_agent=True` cron jobs with `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram`:
- Just `print()` the text report
- System delivers text automatically
- Voice cannot be auto-delivered

### 4. Agent-Mediated Delivery

If the cron job runs with `no_agent=False` (an LLM agent), the agent can use `text_to_speech` to generate audio and the system will deliver it as a voice bubble if the platform supports it. This only works when an agent is present.

## Recommendation

For most cron job alerts, text delivery via `hermes send` or auto-delivery is sufficient. For voice, use the `MEDIA:<path>` syntax — it's the simplest and proven to work from cron agent context.

## Verified On

- Hermes Agent on Windows 10
- Date: 2026-06-19
- `hermes send --to telegram "MEDIA:<path>"` → ✅ MP3 delivered successfully
- `hermes send --to telegram --file audio.mp3` → ❌ UTF-8 decode error (still broken)
