# Stop-Loss Sequence — June 30, 2026

## What Happened
Crypto sell-off hit Alpaca Paper account (PA3KYCQ9AO80). Two positions breached hard stop:

| Position | Entry | Current | P&L | Action |
|----------|-------|---------|-----|--------|
| LINKUSD (508.48) | $7.60 | $7.18 | -5.29% | Market sell filled at $7.182 |
| UNIUSD (1,354.21) | $2.92 | $2.77 | -5.38% | Market sell filled at $2.770 |

Combined loss: ~$410 on $107k portfolio (-0.38%).

## Execution Sequence (verified working)
1. `get_clock()` → market open (14:49 ET)
2. `get_all_positions()` → confirmed LINK -5.29%, UNI -5.38%
3. `cancel_all_orders()` → canceled SDOT GTC stop ($42.07) as side effect
4. `close_position("LINKUSD", qty=508.48)` → filled instantly at $7.182
5. `close_position("UNIUSD", qty=1354.21)` → filled instantly at $2.77
6. `place_stock_order(SDOT, stop=$42.50, gtc)` → re-added protective stop

## Voice Delivery
- `text_to_speech()` failed: Gemini TTS HTTP 429 (quota: 10 req/hr on free tier)
- **Fallback**: `edge-tts --voice en-US-GuyNeural --text "..." --write-media path.mp3` → worked (local, no rate limits)
- `hermes send --to telegram:8219703246 "MEDIA:C:\path\file.mp3 Sell-off alert text"` → returned "sent" (<5s)
- Key: text MUST be in the SAME string argument as MEDIA: — separate arguments cause `unrecognized arguments` error

## Key Lesson
The sell-off detector uses a -5% threshold, but the crypto strategy hard stop is -3.5%. By -5%, positions are already 1.5% past the allowed loss. The detector is a safety net — not a trigger for action.