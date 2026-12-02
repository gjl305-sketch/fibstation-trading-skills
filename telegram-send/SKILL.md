---
name: telegram-send
description: Send messages and media to Telegram via hermes CLI
category: productivity
---

# Telegram Send

Use `hermes send --to telegram` to deliver messages to the user's Telegram chat.

⚠️ **`hermes telegram send` does NOT exist** — `telegram` is not a valid hermes subcommand. The correct command is `hermes send --to telegram`.

## Prerequisites
Telegram delivery requires the Hermes gateway to have discovered Telegram channels. Check first:
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --list          # list available targets
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --list telegram # check telegram specifically
```
If output says "No messaging platforms configured", the gateway needs setup: `hermes gateway setup`.

## Basic Text
```bash
# Correct way (Windows with Hermes JS engine on PATH):
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --to telegram "Your message here"
```

### ⚠️ Critical Pitfall: `hermes` on PATH is NOT the agent CLI

On this Windows environment, `which hermes` resolves to `C:\Users\germi\hermes.exe` — the **Hermes JS engine**, not the Hermes Agent CLI. Running `hermes send --to telegram` directly produces errors like "Unknown command line argument '--to'".

**The actual agent CLI** lives at `C:\Users\germi\AppData\Local\hermes\hermes-agent\hermes` (a Python script). You must invoke it via:
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --to telegram "message"
```

If the `cd` + `python hermes` approach fails, fall back to using the Alpaca MCP tools or direct curl with the bot token from env vars.

## With Voice / Attachments
Use `MEDIA:<path>` in the message text to attach files (images, audio, documents):
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --to telegram "MEDIA:/c/Users/germi/audio_cache/alert.mp3 Trade alert: MSW hit stop."
```

Or read message body from a file:
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --to telegram -f /path/to/report.txt
```

## Target Format
- `telegram` — home channel (default)
- `telegram:CHAT_ID` — specific chat
- `telegram:CHAT_ID:THREAD_ID` — specific thread (forum topic)

### ⚠️ Pitfall: `message_thread_id` Causes 400 "Thread Not Found"

The Hermes-trading bot (`REPLACE_WITH_TELEGRAM_BOT_TOKEN`, @Hermetrading_bot) does **NOT** have forum topic access for the chat. Using `message_thread_id=4395` (from `HERMES_CRON_AUTO_DELIVER_THREAD_ID`) with this bot returns:

```
HTTP 400: Bad Request: message thread not found
```

This applies to both `sendMessage` and `sendAudio`/`sendVoice` endpoints. The `message_thread_id=4395` env var is configured for the cron auto-delivery system (which may route through a different gateway) — do NOT assume the bot token has the same thread access.

**Fix:** Omit `message_thread_id` entirely — send to the `chat_id` without specifying a thread. The message lands in the chat's main stream.

```python
# ❌ FAILS — bot lacks forum topic access
data = {"chat_id": "8219703246", "message_thread_id": 4395, "text": "Alert"}

# ✅ WORKS — no thread_id
data = {"chat_id": "8219703246", "text": "Alert"}
```

When using curl `-F` multipart, simply omit the `message_thread_id` field.

## Notes
- Messages arrive in the user's Telegram automatically
- Use for alerts, reports, and notifications
- Keep messages concise and actionable

## Finding Chat IDs and Bot Tokens

### Chat ID Discovery
**Reference:** `references/python-urllib-telegram-pattern.md` — complete working code for cron text + voice delivery.

**Reference:** `references/cron-hermes-send-timeout.md` — why `hermes send` fails in cron and the fix.

When you need a chat_id and don't know it, check these sources in order:
1. **Cron jobs.json** — `grep -r "chat_id" /c/Users/germi/AppData/Local/hermes/profiles/*/cron/jobs.json` — cron delivery configs always have the active chat_id
2. **Profile .env** — `grep -i "TELEGRAM.*CHAT\|TELEGRAM.*CHANNEL\|TELEGRAM.*HOME" /c/Users/germi/AppData/Local/hermes/profiles/<profile>/.env`
3. **Session history** — `session_search(query="telegram chat_id")` may surface prior delivery configs

### Bot Token Discovery Across Profiles

The hermes-trading profile token (`TELEGRAM_BOT_TOKEN_CLOUDFLARE_OWNED`) may be **expired/dead**. Always verify before use by calling `getMe`. Scan ALL profiles for working tokens:

```bash
# List all Telegram bot tokens across profiles
for f in /c/Users/germi/AppData/Local/hermes/profiles/*/.env; do
  echo "=== $f ==="
  grep -i "TELEGRAM" "$f" 2>/dev/null
done

# Test each one directly (avoid ${VAR} with colons — see pitfall below)
for TOKEN in "REPLACE_WITH_TELEGRAM_BOT_TOKEN" "REPLACE_WITH_TELEGRAM_BOT_TOKEN" "REPLACE_WITH_TELEGRAM_BOT_TOKEN" "REPLACE_WITH_TELEGRAM_BOT_TOKEN"; do
  curl -s "https://api.telegram.org/bot${TOKEN}/getMe" | python -c "import sys,json; d=json.load(sys.stdin); print(d.get('ok'), d.get('result',{}).get('username','N/A'))"
done
```

**Known working bots (as of June 2026):**
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @GermL_Bot (alpaca-crypto, moomoo profiles)
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @Hermesquantumnexusbot (cloudforge profile)
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @Hermetrading_bot (hermes-trading profile)
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @jarvishermeshome_bot (jarvis profile)
- Chat ID for all: `8219703246` (user @Germtime)

## Cron Context — Auto-Delivery (CRITICAL)

**When running as a cron job**, `hermes send --to telegram` DOES NOT WORK. It will time out (30-120s) every time. Root cause:
- The bot token lives in the Hermes **gateway** config, NOT in shell environment variables
- `hermes send` re-discovers plugins on every invocation, triggering agent.log lock contention with the running gateway
- No TELEGRAM_BOT_TOKEN is available in the cron shell — `env | grep TELEGRAM` returns nothing for BOT_TOKEN

### ⚠️ UPDATE (June 30, 2026): `hermes send` CAN work in cron — with explicit chat_id

In a cron job context on this Windows environment, `hermes send --to telegram:CHAT_ID` **succeeded instantly** (returned "sent" in <5s) for both text AND voice (`MEDIA:<path>`). This contradicts the earlier claim that it always times out.

**Working pattern (verified June 30, 2026):**
```bash
HERMES=/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/hermes

# Text delivery — WORKS in cron
$HERMES send --to telegram:8219703246 "Your alert text here"

# Voice delivery — WORKS in cron
$HERMES send --to telegram:8219703246 "MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_xxx.mp3"
```

**Key difference:** The earlier failures used `--to telegram` (no chat_id, relies on gateway-discovered home channel). Specifying the explicit `chat_id` bypasses discovery and works.

**Recommendation:** Try `hermes send --to telegram:CHAT_ID` first in cron. If it times out, fall back to direct Bot API (see below).

### Correct cron delivery mechanism

If `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` is set (check with `env | grep AUTO_DELIVER`), the cron system auto-delivers your final response text to Telegram. You do NOT need to call any API — just produce your report as output.

**Auto-delivery is text-only.** For voice in cron, use `hermes send --to telegram:CHAT_ID "MEDIA:<path>"` (preferred) or direct Bot API fallback.

### Voice delivery from cron

**Preferred method (verified June 30, 2026):** Use `hermes send --to telegram:CHAT_ID "MEDIA:<path>"` — works for MP3 files generated by `text_to_speech`.

**⚠️ CRITICAL UPDATE (2026-07-13):** `hermes send` **times out in cron jobs** even with explicit chat_id. The June 30 claim only applied to interactive sessions with gateway access. In detached cron (Task Scheduler, cron, systemd), it hangs on plugin discovery + agent.log lock contention.

**For cron deliveries, use direct Bot API via `urllib`** — see `references/python-urllib-telegram-pattern.md` (verified working 2026-07-13) and `references/cron-hermes-send-timeout.md` for root cause analysis.

⚠️ **MEDIA + text must be in ONE string.** To include a caption, append it in the same argument:
```bash
$HERMES send --to telegram:8219703246 "MEDIA:C:\path\file.mp3 Sell-off alert - LINK and UNI stopped out"
```
Passing them as separate arguments (`"MEDIA:..." "text"`) causes `unrecognized arguments` error.

**Fallback if `hermes send` times out:** Use direct Bot API via curl or Python urllib (see below).

**⚠️ TTS Tool Failure Fallback:** The built-in `text_to_speech` tool can hit rate limits (Gemini TTS free tier: 10 requests/hour). When it returns HTTP 429, do NOT retry — fall back to `edge-tts` CLI which is always available. Two good voices:

```bash
# edge-tts is on PATH: /c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/edge-tts
cd /c/Users/germi/AppData/Local/hermes

# Female voice (default)
edge-tts --voice en-US-JennyNeural \
  --text "Your alert text here. Keep concise — 30-40 seconds." \
  --write-media audio_cache/alert_output.mp3

# Male voice (alternative)
edge-tts --voice en-US-GuyNeural \
  --text "Your alert text here." \
  --write-media audio_cache/alert_output.mp3
```

Then send the generated MP3 via Telegram as usual (sendAudio). No need to pre-warm or rate-limit — edge-tts runs locally with no quota.

If `hermes send` times out, use the direct Telegram Bot API. But first you need credentials from the profile .env file:

```bash
# Grab credentials from the profile where the Telegram bot is configured
# NOTE: Token variable name may not be exactly TELEGRAM_BOT_TOKEN — check for
# alternatives like TELEGRAM_BOT_TOKEN_CLOUDFLARE_OWNED
grep -i "TELEGRAM.*TOKEN\\|TELEGRAM.*CHAT\\|TELEGRAM.*CHANNEL" /c/Users/germi/AppData/Local/hermes/profiles/hermes-trading/.env

# Then extract the actual values
BOT_TOKEN="your_bot_token_here"  # from grep output above
CHAT_ID="your_chat_id_here"      # from TELEGRAM_HOME_CHANNEL

# Send voice file (MP3 is accepted as voice message via sendAudio endpoint)
curl -s -X POST "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/sendAudio" \
  -F chat_id="8219703246" \
  -F audio=@"/path/to/voice.mp3" \
  -F title="Alert Title"
```

**⚠️ Critical MSYS pitfall: `${VAR}` expansion breaks with bot tokens in MSYS/bash.**  On this Windows environment (MSYS/git-bash), `${BOT_TOKEN}` containing a colon causes the shell to mangle the URL. The variable expands correctly in the shell, but curl sends a malformed request that Telegram rejects with 404 — even though `getMe` with the exact same variable works fine.

**Never use `${BOT_TOKEN}` in the curl URL on MSYS.** Inline the token directly:
```bash
# WRONG — returns 404:
curl "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" ...

# RIGHT:
curl "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/sendMessage" ...
```

Same applies to `-F` multipart data — `-F chat_id="${CHAT_ID}"` works fine because chat IDs are numeric with no colons. Only the bot token in the URL path is affected.

**⚠️ MSYS `--data-binary @file` path translation issue (confirmed 2026-06-30).** When using `--data-binary @/tmp/file.json` in MSYS, curl may return exit code 26 (file read error) because `/tmp/` in MSYS maps to a different location than what curl expects. Solutions:
```bash
# ❌ FAILS — exit code 26
curl ... --data-binary @/tmp/alert.json

# ✅ WORKS — pipe via cat (MSYS translates the path)
cat "/c/Users/germi/path/to/payload.json" | curl ... --data-binary @-

# ✅ WORKS — use full Windows path
curl ... --data-binary @"C:/Users/germi/path/to/payload.json"
```

**⚠️ Pitfall: `sendAudio` title must be ASCII-only.** Non-ASCII characters in the `title` field (em-dash `—`, emoji, accented letters) cause `400: audio title must be encoded in UTF-8`. The title field in curl `-F` is interpreted as ASCII on MSYS, and non-ASCII bytes break the multipart boundary. Use plain ASCII only:

### Sending formatted text + voice together

Voice sent via `sendAudio` (MP3 format) cannot carry a caption reliably. Use two calls:

```bash
# Step 1: Write payload to temp file (safest way to handle UTF-8 + HTML)
cat > /tmp/tg_payload.json << 'PAYLOADEOF'
{"chat_id":"8219703246","parse_mode":"HTML","text":"<b>Trade Alert</b>\n\nKey info here"}
PAYLOADEOF

# Step 2: Send audio (MP3 via sendAudio — NOT sendVoice, which requires OGG/OPUS)
curl -s -X POST "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/sendAudio" \
  -F chat_id="8219703246" \
  -F audio=@"/path/to/voice.mp3" \
  -F title="Alert Title" \
  -F performer="Hermes Scanner"

# Step 3: Send formatted text separately
curl -s -X POST "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/sendMessage" \
  -H "Content-Type: application/json" \
  --data-binary @/tmp/tg_payload.json

# Step 4: Clean up
rm -f /tmp/tg_payload.json
```

The JSON payload file avoids all encoding issues. Write it with `write_file` tool (which handles UTF-8 properly), then reference it from curl.

**sendVoice vs sendAudio:** `sendVoice` expects OGG/OPUS format (from Telegram voice messages). `sendAudio` accepts MP3, which is what `edge-tts` produces. Using `sendVoice` with MP3 gives 404 — always use `sendAudio` for local TTS files.

See `references/cron-send-verification-20260630.md` for evidence that `hermes send` works in cron with explicit chat_id.

**⚠️ Pitfall: `sendAudio` title must be ASCII-only.** Non-ASCII characters in the `title` field (em-dash `—`, emoji, accented letters) cause `400: audio title must be encoded in UTF-8`. The title field in curl `-F` is interpreted as ASCII on MSYS, and non-ASCII bytes break the multipart boundary. Use plain ASCII only:
# ❌ FAILS — em dash in title
curl ... -F title="Premarket Alert — June 29"

# ✅ WORKS — ASCII only
curl ... -F title="Premarket Alert - June 29"
```

Python `urllib.request` has the same constraint: the `title` field in the multipart body must use ASCII-safe text. See `references/python-urllib-telegram-pattern.md`.

### Priority order for cron delivery

1. **`hermes send --to telegram:CHAT_ID`** — try this first (verified working June 30, 2026 for both text and voice). Fast (<5s) when explicit chat_id is provided.
2. **Auto-delivery** (if `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` is set) — cron system handles text-only final response. Voice still needs explicit send.
3. **Python `urllib.request`** (recommended for voice + text from cron) — write a `.py` file, run it with `python script.py`. Handles UTF-8, multipart, and MSYS paths without the shell encoding issues that plague curl. See `references/python-urllib-telegram-pattern.md` for full code templates. For the **sendAudio (MP3) multipart variant** confirmed working on 2026-07-06, see the `premarket-momentum-alerts` skill's `references/python-urllib-text-and-voice.md` — includes both text JSON + voice multipart in a single script.
4. **Direct Telegram Bot API via curl** — works for simple ASCII-only payloads. Breaks on MSYS with:
   - Non-ASCII title in `sendAudio` (`400: audio title must be encoded in UTF-8`)
   - Emoji in `-d` inline payloads (`400: text must be encoded in UTF-8`)
   - `--data-binary @file` (exit code 26 — MSYS path issue)
5. **`hermes send` without chat_id** — LAST RESORT ONLY, expect 15-120s delay and potential total failure in cron (gateway discovery required)

### Fallback: curl with bot token from env
When not in cron context (interactive session, gateway running), attempt `hermes send` first. If it fails or times out:
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && python hermes send --to telegram "message"
```
On timeout, fall back to direct curl with the bot token discovered from the .env files (see voice delivery section above for credential extraction).
