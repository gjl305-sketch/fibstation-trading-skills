# Premarket Scan — Monday July 6, 2026 @ 06:36 AM ET

## Context
- **Day:** Monday after 3-day holiday weekend (Jul 3 closed for Independence Day)
- **Time:** 06:36 AM ET (premarket session, 2.5h before regular open)
- **Carryover:** CLRO +101% from Thursday Jul 2 carried momentum through the weekend
- **TV scanner:** Returned 10 quality setups at 06:36 AM (confirmed pre-8-AM capability with carryover)

## Results

| # | Symbol | Price | Float | Gap | Vol (rel) | Score |
|---|--------|-------|-------|-----|-----------|-------|
| 1 | CLRO | $6.48 | 740K | +101.2% | 2,390x | 85 |
| 2 | DSY | $4.47 | 1.3M | +55.2% | 49x | 85 |
| 3 | SDEV | $1.37 | 1.6M | +31.7% | 23x | 75 |
| (7 more setups, 75 ≥ score ≥ 50) | | | | | | |

## Delivery Validation

Two-step delivery pattern confirmed working:

### Step 1 — Text (hermes send --file)
```
hermes send --to telegram:8219703246 --file "C:/Users/germi/AppData/Local/hermes/scripts/_premarket_report.txt"
→ "sent" (exit 0, ~2s)
```
**Confirmed:** `hermes send --to telegram:CHAT_ID --file` works reliably from cron. The `--file` flag avoids shell escaping issues with emoji-heavy content. Write report to a temp file in `C:/Users/germi/AppData/Local/hermes/scripts/_premarket_report.txt`, send, then `rm -f` it.

### Step 2 — Voice (text_to_speech + curl -F)
```
text_to_speech(output_path="C:/Users/germi/AppData/Local/hermes/audio_cache/premarket_alert_20260706.mp3")
→ edge provider, success on first try, 42s mp3
```

```
curl -F chat_id="8219703246" -F voice=@"/path/to/voice.mp3" -F "caption=Voice alert - symbols +pct"
→ {"ok":true, ...}
```

### Trap avoided: curl -F caption with emoji
First attempt with `-F caption="🎙️ Voice alert — CLRO +101%..."` failed:
```
{"ok":false, "error_code":400, "description":"Bad Request: strings must be encoded in UTF-8"}
```
**Fix:** Stripped emojis from caption → succeeded immediately. `curl -F` text fields have the same emoji limitation as `-d` JSON payloads.

### text_to_speech (edge) — first attempt success
- Used `C:/Users/...` forward-slash path → no MSYS path munging (file landed at expected location)
- edge provider (not Gemini) → no quota concerns
- 42 seconds, 254KB → well under Telegram's voice message limits

## Key Takeaways
1. CLRO's Friday carryover continued into Monday premarket — same symbol, same pattern at 6:36 AM as the 5:19 AM scan
2. `hermes send --file` for text + `curl -F` (emoji-stripped caption) for voice is a reliable cron-compatible dual-delivery pattern
3. `text_to_speech` with `output_path="C:/Users/..."` (forward slashes) avoids the MSYS path corruption bug
