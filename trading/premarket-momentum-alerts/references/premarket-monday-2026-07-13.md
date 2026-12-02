# Premarket Alert — Monday July 13, 2026 (05:04 CT / 06:04 ET)

## Session Summary

**Trigger:** Scheduled cron job (premarket scanner)
**Profile:** default
**Script:** `scripts/premarket-alert.py` — **WORKING** (confirmed exists at default profile)
**Time:** 2026-07-13 05:04 CT (06:04 ET) — premarket window
**Result:** 9 quality setups found, text + voice delivered to Telegram

---

## Execution Steps

### 1. Run Scanner
```bash
python "C:/Users/germi/AppData/Local/hermes/scripts/premarket-alert.py"
```
**Output:** 9 quality setups with scores 70-85. Top 3:
- **GMM** — $4.57, 1.7M float, 197x vol, +147%, Score 85
- **JZXN** — $2.17, 1.4M float, 789x vol, +85%, Score 85
- **SUNE** — $3.83, 3.4M float, 22x vol, +50%, Score 70

Each includes full entry plan: entry price, position size, hard stop (-3.5%), T1 (+8%), T2 (+10% trail), T3 (+15% exit).

### 2. Generate Voice Alert
Used `text_to_speech` tool with concise template:
```
"Alert! Found 9 quality setups. Top three: GMM at $4.57, 1.7M float, 197x volume, up 147%. Entry $4.57, stop $4.41, target $5.26. JZXN at $2.17, 1.4M float, 789x volume, up 85%. Entry $2.17, stop $2.09, target $2.50. SUNE at $3.83, 3.4M float, 22x volume, up 50%. Entry $3.83, stop $3.70, target $4.40. Be fast, be decisive."
```
**Output:** `C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260713_050424.mp3`

### 3. Send Text Alert
```bash
hermes send --to "telegram:8219703246" "🚨 PREMARKET ALERT — 06:04 AM ET ..."
```
**Delivery:** Successful (exit code 0)
**Chat ID:** Numeric `8219703246` (not display name — avoids resolution failure)

### 4. Send Voice Alert
```bash
hermes send --to "telegram:8219703246" "Premarket alert voice MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260713_050424.mp3"
```
**Delivery:** Successful (exit code 0)
**Note:** Used `MEDIA:` syntax (not `--file` — that reads as text). Voice sent as native Telegram voice message.

---

## Key Validations

| Item | Status | Notes |
|------|--------|-------|
| `premarket-alert.py` exists | ✅ | `scripts/premarket-alert.py` in default profile |
| Scanner output quality | ✅ | 9 setups, scores 70-85, entry plans included |
| TTS generation | ✅ | edge-tts via `text_to_speech` tool, concise template |
| Telegram text delivery | ✅ | `hermes send --to telegram:8219703246` |
| Telegram voice delivery | ✅ | `MEDIA:` syntax in message body |
| Numeric chat ID usage | ✅ | Avoids "Could not resolve" display name error |

---

## Cron Configuration

The `premarket-alert` cron job runs every 3 minutes, 4AM-10AM ET, Mon-Fri. This session executed at 06:04 ET (within window). The script itself works 4AM-4PM ET with dynamic headers:
- "PREMARKET" (4:00-9:30)
- "LIVE MOMENTUM" (9:30-11:00)  
- "AFTERNOON MOMENTUM" (11:00-16:00)

---

## Notes for Future Sessions

1. **Script is now confirmed working** at `scripts/premarket-alert.py` (default profile). No need to fall back to `cron-tv-scan.py` pipeline unless this script regresses.
2. **Voice template is standardized** — use the exact format: `"Alert! Found [N] quality setups. [Symbol] at [price], [float] float, [volume] volume. Entry [price], stop [stop], target [target]. Be fast, be decisive."`
3. **Telegram delivery** — always use numeric chat ID `8219703246` with `--to telegram:8219703246`. Voice via `MEDIA:` syntax.
4. **If TTS fails (429 quota)** — fall back to edge-tts CLI: `/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/edge-tts --voice en-US-GuyNeural --text "..." --write-media /path/to/alert.mp3`
5. **If `hermes send` times out** — use direct Bot API via Python urllib (see `references/python-urllib-text-and-voice.md`)

---

## Critical Learning — Delivery Method Reliability

**`hermes send` is intermittently unreliable from cron jobs.** 
- First run (06:04 ET): `hermes send` worked perfectly (exit code 0, <5s)
- Second run (07:22 ET): `hermes send` timed out at 60s (gateway lock contention on agent.log)
- **Direct Telegram Bot API via Python aiohttp/urllib works consistently** in ~2s total

**Recommended priority for cron delivery:**
1. **Python aiohttp direct Bot API** — Primary. No gateway dependency, handles emoji/UTF-8 natively, multipart voice upload clean. Verified 2026-07-13.
2. **`hermes send --to telegram:CHAT_ID --file <text_file>`** — Secondary. Works when gateway is healthy but may timeout during busy periods.
3. **Direct Bot API via curl** — Tertiary. JSON payload must use `--data-binary @file` to avoid emoji encoding issues.
4. **Auto-delivery** — If `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` is set.

---

## Related References

- `references/premarket-monday-2026-07-06.md` — Previous Monday scan (3-day weekend carryover pattern)
- `references/premarket-monday-2026-07-13-second-run.md` — **Second run same day (07:22 ET)**: `hermes send` timed out, direct Bot API (aiohttp) succeeded
- `references/premarket-delivery-2026-06-30.md` — TTS fallback + direct Bot API pattern
- `references/python-urllib-text-and-voice.md` — Combined text+voice delivery script
- `references/media-syntax-delivery.md` — `MEDIA:` syntax worked example