# Premarket Alert Cron Run — 2026-07-13 10:04 AM CT

## Session Summary

Successful cron job execution of the premarket alert scanner. The working `scripts/premarket-alert.py` returned 7 quality setups. Both text and voice alerts delivered to Telegram.

## Working Pattern (Cron Context)

### 1. Run Scanner
```bash
python "C:/Users/germi/AppData/Local/hermes/scripts/premarket-alert.py"
```
**Result:** 7 quality setups (top 3: VEEE +161% 52x vol 443K float, MIMI +43% 35x vol 1.5M float, QTTB +61% 17x vol 9.5M float)

### 2. Generate Voice (text_to_speech tool)
```python
text_to_speech(text="Alert! Found 7 quality setups. Top pick VEEE at twelve sixty, four forty three K float, fifty two x volume. Entry twelve sixty, stop twelve sixteen, target thirteen sixty one. Second MIMI at three oh eight, one point five M float, thirty five x volume. Third QTTB at eighteen oh two, nine point five M float, seventeen x volume. Be fast, be decisive.")
```
**Output:** `C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260713_090431.mp3`

### 3. Send Text + Voice to Telegram
```bash
# Text message with MEDIA: reference to voice file
hermes telegram send --text "🔥 **LIVE MOMENTUM ALERT — 10:04 AM ET**
⏰ Monday, July 13

Found **7 quality setups!**

========================================
🎯 **#1 NASDAQ:VEEE — Score 85**
========================================
  Price: $12.60 | Float: 443K
  Move: +161.4% | Vol: 52x
  🔥 MICRO FLOAT | 🚀 MASSIVE VOL (52x) | 💰 HUGE MOVE (+161%)

  📋 **ENTRY PLAN:**
    Entry: $12.60 (396 shares)
    Stop: $12.16 (-3.5%)
    T1: $13.61 (+8%) — sell 50%
    T2: $13.86 (+10%) — trail stop
    T3: $14.49 (+15%) — exit

... (remaining setups)

MEDIA:C:\\Users\\germi\\AppData\\Local\\hermes\\audio_cache\\tts_20260713_090431.mp3"
```

**Delivery:** Both text and voice received in chat_id `8219703246` (home channel).

## Key Validations

| Component | Status | Notes |
|-----------|--------|-------|
| `premarket-alert.py` | ✅ Working | Confirmed 2026-07-13 05:04 CT (9 setups) and 10:04 CT (7 setups) |
| `text_to_speech` tool | ✅ Working | Edge provider, concise template, ~30s audio |
| `hermes telegram send` | ✅ Working | Numeric chat_id `8219703246`, MEDIA: syntax for voice |
| Voice template | ✅ Validated | "Alert! Found [N] quality setups. [Symbol] at [price], [float] float, [volume] volume. Entry [price], stop [stop], target [target]. Be fast, be decisive." |

## Notes for Future Cron Runs

- The `text_to_speech` tool (Gemini/Edge provider) works directly from cron — no need for edge-tts CLI unless quota exhausted (429)
- `hermes telegram send --text` with `MEDIA:` path in body delivers both in one call
- Numeric chat_id `8219703246` is stable across profiles
- Shared notes updated at `scripts/shared-notes.md` for cross-agent visibility