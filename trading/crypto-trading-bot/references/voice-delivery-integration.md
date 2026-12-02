# Voice Delivery Integration (Session 2026-06-08)

## Cron Voice Delivery Script

The `cron-voice-deliver.py` script at `/c/Users/germi/AppData/Local/hermes/scripts/cron-voice-deliver.py` generates TTS audio for cron job alerts.

### Usage
```bash
python3 C:/Users/germi/AppData/Local/hermes/scripts/cron-voice-deliver.py "YOUR_ALERT_SUMMARY_HERE"
```

### Output
Returns absolute MP3 file path (e.g., `C:\Users\germi\AppData\Local\Temp\hermes_voice_ysp7qu7q.mp3`)

### Integration in Agent Response
Include the voice file in final response using:
```
MEDIA:<absolute_path>
```

Example:
```
MEDIA:C:\Users\germi\AppData\Local\Temp\hermes_voice_ysp7qu7q.mp3
```

### Voice Summary Guidelines
- Keep brief: 2-3 sentences max
- Focus on key signals only (entries, fills, risk events)
- Skip if alert was [SILENT] — no voice delivery for silent runs
- Use for Telegram companion or local playback

### Specific Stop Monitor Voice Template
When a crypto stop monitor run produces stop hits or warnings, use this exact urgent voice:

```text
Crypto stop alert! [Symbol] hit stop at [price]. Loss [X]%. Execute exit now.
```

Generate it with `text_to_speech` and include `MEDIA:<absolute_path>` in the final response for Telegram delivery. Do NOT generate voice when only healthy positions are reported.

### Session 2026-06-08 Cycle 1 (03:36 UTC) Result
Voice delivery worked correctly. Script returned MP3 path, agent included `MEDIA:` tag in final response for downstream delivery.

### Session 2026-06-08 Cycle 2 (04:38 UTC) Result
Voice delivery worked for multi-action summary (2 scale-outs + 1 new entry). Script: `cron-voice-deliver.py` at `/c/Users/germi/AppData/Local/hermes/scripts/`. Output: `C:\\Users\\germi\\AppData\\Local\\Temp\\hermes_voice_2zeo037j.mp3`. Included in final response via `MEDIA:` tag.

### Session 2026-06-08 Cycle 3 (07:30 UTC) Result
Voice delivery worked for scale-out execution summary (2 fills: LINK @ $7.882, ETH @ $1,674). Output: `C:\\\\Users\\\\germi\\\\AppData\\\\Local\\\\Temp\\\\hermes_voice_9x1nd6sb.mp3`. Included in final response via `MEDIA:` tag. Key signals: all 11 major pairs bullish MACD with rising histogram, no new entries (vol < 1.5x), stop monitor healthy.

### Session 2026-06-08 Cycle 4 (08:15 UTC) Result
Voice delivery worked for 15-min cycle summary (no new entries, 5 scale-outs placed). Output: `C:\\\\Users\\\\germi\\\\AppData\\\\Local\\\\Temp\\\\hermes_voice_8gumrm3v.mp3`. Included in final response via `MEDIA:` tag. Key signals: no pair met all entry criteria (BULLISH MACD + histogram UP + vol_ratio > 1.5x), scale-outs for DOGE/ADA/AAVE/PEPE placed, ETH/LINK 30% orders open, stop monitor healthy.

## Volume Ratio Reality — Confirmed (Session 2026-06-08)

### Cycle 1 (03:36 UTC Scan)
During UTC night/early morning, **all 13 major Alpaca pairs had vol_ratio < 1.5x**:

| Symbol | Vol Ratio | Status |
|--------|-----------|--------|
| BTC    | 0.54x | Below threshold |
| ETH    | 0.75x | Below threshold |
| SOL    | 0.15x | Below threshold |
| AVAX   | 0.17x | Below threshold |
| DOGE   | 0.58x | Below threshold |
| LINK   | 0.83x | Below threshold |
| DOT    | 0.35x | Below threshold |
| ADA    | 0.05x | Below threshold |
| XRP    | **1.29x** | **Highest, still < 1.5x** |
| LTC    | 0.00x | No volume data |
| BCH    | 0.00x | No volume data |
| UNI    | 0.00x | No volume data |
| AAVE   | 0.04x | Below threshold |

### Cycle 2 (04:34 UTC Scan) — REST API with `start=` Parameter
| Symbol | Vol Ratio | Status |
|--------|-----------|--------|
| BTC    | 0.69x | Below threshold |
| ETH    | **3.20x** | **Above threshold (already in position)** |
| SOL    | 0.58x | Below threshold |
| AVAX   | 0.32x | Below threshold |
| DOGE   | 0.45x | Below threshold |
| LINK   | 1.47x | Close, still < 1.5x |
| DOT    | 0.06x | Below threshold |
| ADA    | 0.26x | Below threshold |
| XRP    | 0.14x | Below threshold |
| UNI    | 0.02x | Below threshold |
| **AAVE** | **2.06x** | **Only new entry — triggered buy** |

**Key insight**: The 1.5x volume filter correctly suppresses entries during low-activity hours. No false signals generated. This is expected behavior — accept fewer but higher-quality trades.

**All pairs showed bullish MACD with rising histogram** (except AVAX, SOL, XRP, DOT, PEPE) — momentum regime is intact, just lacking volume conviction.

## Scale-Out Validation — Confirmed (Session 2026-06-08)

### Cycle 1 (03:36 UTC)
Limit orders for 50% scale-outs work reliably on Alpaca crypto:

| Position | Scale-Out Target | Limit Price | Result |
|----------|------------------|-------------|--------|
| ETHUSD   | 50% @ +5%        | $1,642.83   | **FILLED at $1,679.63** (better than limit) |
| LINKUSD  | 50% @ +5.4%      | $7.875      | Order placed (GTC, pending) |

### Cycle 2 (04:38 UTC)
| Position | Scale-Out Target | Limit Price | Result |
|----------|------------------|-------------|--------|
| ETHUSD   | 50% @ +6.4%      | $1,660.00   | Order placed (GTC, pending_new) |
| LINKUSD  | 50% @ +4.9%      | $7.87       | Order placed (GTC, new) |

- No stop orders needed for scale-outs — limit sells queue and fill when price reaches target
- ETH filled at better price than limit (Cycle 1) demonstrates tight crypto spreads
- Remaining positions protected by 1-min stop monitor cron (`crypto-stop-monitor-1min`)

## Stop Monitor Health — Verified (Session 2026-06-08)

The `crypto-stop-monitor-1min` cron runs every minute:
- Last run: 03:34 UTC — status: ok
- Enforces stops programmatically via market orders (Alpaca crypto doesn't support stop/stop_limit order types)
- No action needed from 15-min scanner — just verify cron health each cycle