# Premarket Alert — Monday July 13, 2026 (Second Run at 07:22 ET / 06:22 CT)

## Session Summary

**Trigger:** Scheduled cron job (premarket scanner) — second execution on same day
**Profile:** default
**Script:** `scripts/premarket-alert.py` — WORKING
**Time:** 2026-07-13 06:22 CT (07:22 ET) — premarket window
**Result:** 9 quality setups found (identical to first run), text + voice delivered to Telegram via **direct Telegram Bot API** (not `hermes send`)

---

## Execution Steps

### 1. Run Scanner
```bash
python "C:/Users/germi/AppData/Local/hermes/scripts/premarket-alert.py"
```
**Output:** 9 quality setups with scores 70-85. Top 3 identical to first run:
- **GMM** — $4.57, 1.7M float, 197x vol, +147%, Score 85
- **JZXN** — $2.17, 1.4M float, 789x vol, +85%, Score 85
- **SUNE** — $3.83, 3.4M float, 22x vol, +50%, Score 70

Each includes full entry plan: entry price, position size, hard stop (-3.5%), T1 (+8%), T2 (+10% trail), T3 (+15% exit).

### 2. Generate Voice Alert
Used `text_to_speech` tool with concise template:
```
"Alert! Found 9 quality setups. Top three: GMM at $4.57, 1.7M float, 197x volume, up 147%. Entry $4.57, stop $4.41, target $5.26. JZXN at $2.17, 1.4M float, 789x volume, up 85%. Entry $2.17, stop $2.09, target $2.50. SUNE at $3.83, 3.4M float, 22x volume, up 50%. Entry $3.83, stop $3.70, target $4.40. Be fast, be decisive."
```
**Output:** `C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260713_062252.mp3` (53s duration)

### 3. Send Text Alert — Direct Telegram Bot API (Python aiohttp)
`hermes send --to telegram:8219703246` **timed out at 60s** (gateway lock contention).

**Fallback used:** Python `aiohttp` script calling Telegram Bot API directly:
```python
import asyncio, aiohttp, json

async def send_telegram():
    token = 'REPLACE_WITH_TELEGRAM_BOT_TOKEN'
    chat_id = '8219703246'
    url = f'https://api.telegram.org/bot{token}/sendMessage'
    text = '''🚨 PREMARKET ALERT — 07:22 AM ET
⏰ Monday, July 13

Found 9 quality setups!

🎯 #1 NASDAQ:GMM — Score 85
  Price: $4.57 | Float: 1.7M
  Move: +147.0% | Vol: 197x
  🔥 MICRO FLOAT | 🚀 MASSIVE VOL (197x) | 💰 HUGE MOVE (+147%)

  📋 ENTRY PLAN:
    Entry: $4.57 (1094 shares)
    Stop: $4.41 (-3.5%)
    T1: $4.94 (+8%) — sell 50%
    T2: $5.03 (+10%) — trail stop
    T3: $5.26 (+15%) — exit

🎯 #2 NASDAQ:JZXN — Score 85
  Price: $2.17 | Float: 1.4M
  Move: +85.5% | Vol: 789x
  🔥 MICRO FLOAT | 🚀 MASSIVE VOL (789x) | 💰 HUGE MOVE (+85%)

  📋 ENTRY PLAN:
    Entry: $2.17 (2304 shares)
    Stop: $2.09 (-3.5%)
    T1: $2.34 (+8%) — sell 50%
    T2: $2.39 (+10%) — trail stop
    T3: $2.50 (+15%) — exit

🎯 #3 NASDAQ:SUNE — Score 70
  Price: $3.83 | Float: 3.4M
  Move: +49.6% | Vol: 22x
  ⭐ ULTRA LOW | 🚀 MASSIVE VOL (22x) | 📈 STRONG (+50%)

  📋 ENTRY PLAN:
    Entry: $3.83 (1305 shares)
    Stop: $3.70 (-3.5%)
    T1: $4.14 (+8%) — sell 50%
    T2: $4.21 (+10%) — trail stop
    T3: $4.40 (+15%) — exit

⚠️ Verify catalyst before entry!
⚠️ NO CHASING — be fast and decisive
⚠️ Hard stop at -3.5% — NEVER widen'''
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json={'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'}) as resp:
            result = await resp.json()
            print(json.dumps(result, indent=2))

asyncio.run(send_telegram())
```
**Delivery:** Successful — `ok: true`, message_id 1499, delivered in ~1.5s

### 4. Send Voice Alert — Direct Telegram Bot API (Python aiohttp)
```python
import asyncio
import aiohttp
import json

async def send_voice():
    token = 'REPLACE_WITH_TELEGRAM_BOT_TOKEN'
    chat_id = '8219703246'
    url = f'https://api.telegram.org/bot{token}/sendVoice'
    audio_path = r'C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260713_062252.mp3'
    
    with open(audio_path, 'rb') as f:
        audio_data = f.read()
    
    data = aiohttp.FormData()
    data.add_field('chat_id', chat_id)
    data.add_field('voice', audio_data, filename='alert.mp3', content_type='audio/mpeg')
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, data=data) as resp:
            result = await resp.json()
            print(json.dumps(result, indent=2))

asyncio.run(send_voice())
```
**Delivery:** Successful — `ok: true`, message_id 1500, voice duration 53s, delivered in ~0.5s

---

## Key Validations

| Item | Status | Notes |
|------|--------|-------|
| `premarket-alert.py` exists | ✅ | `scripts/premarket-alert.py` in default profile |
| Scanner output quality | ✅ | 9 setups, scores 70-85, entry plans included |
| TTS generation | ✅ | `text_to_speech` tool, edge-tts, concise template |
| Telegram text delivery | ✅ | **Direct Bot API (aiohttp)** — `hermes send` timed out |
| Telegram voice delivery | ✅ | **Direct Bot API (aiohttp)** — `hermes send` timed out |
| Numeric chat ID usage | ✅ | `8219703246` |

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

## Notes for Future Sessions

1. **Script is confirmed working** at `scripts/premarket-alert.py` (default profile). No fallback pipeline needed.
2. **Voice template is standardized** — use: `"Alert! Found [N] quality setups. [Symbol] at [price], [float] float, [volume] volume. Entry [price], stop [stop], target [target]. Be fast, be decisive."`
3. **Telegram delivery** — **Prefer direct Bot API via Python aiohttp** for cron jobs. Write a small script with `write_file`, execute with `terminal()`, clean up. Avoids `hermes send` gateway lock contention entirely.
4. **If TTS fails (429 quota)** — fall back to edge-tts CLI: `/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/edge-tts --voice en-US-GuyNeural --text "..." --write-media /path/to/alert.mp3`
5. **Two runs same day** — This is the second cron execution on 2026-07-13 (first at 06:04 ET). Both found identical setups (GMM/JZXN/SUNE as top 3).

---

## Related References

- `references/premarket-monday-2026-07-13.md` — First run (06:04 ET), `hermes send` worked
- `references/premarket-delivery-2026-06-30.md` — TTS fallback + direct Bot API pattern
- `references/python-urllib-text-and-voice.md` — Combined text+voice delivery script (urllib version)
- `references/media-syntax-delivery.md` — `MEDIA:` syntax worked example