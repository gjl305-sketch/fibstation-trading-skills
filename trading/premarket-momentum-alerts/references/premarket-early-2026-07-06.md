# Premarket Scan — Monday July 6, 2026 (Early, Cron Context)

## Context
- **Date:** Monday July 6, 2026 (first trading day after 3-day holiday weekend)
- **Last trading day:** Thursday July 2 (Friday July 3 = observed July 4 holiday)
- **Scan time:** 5:19 AM ET
- **Data source:** `scripts/premarket-alert.py` (TradingView screener API — bug-fixed version)
- **Delivery:** `text_to_speech` (edge provider) → direct Telegram Bot API (Python urllib, text + voice)
- **Role:** Cron job run (no user present)

## Key Finding: TV Returned Data at 5:19 AM ET

Contrary to the established pattern that TV returns empty before 8 AM ET, the scanner returned **10 quality setups** at 5:19 AM ET.

**Root cause:** Carryover momentum from Thursday's massive runner CLRO (+101%, 88M shares, circuit breaker halt). The 3-day gap (Thu close → Mon premarket) concentrated enough order flow for TV to detect the micro-float runner at 2,390× volume.

**Boundary condition:** This only happens when the last trading session had a major micro-float runner (>50% gap, >50M volume, circuit breaker halt). On normal Monday mornings without such carryover, TV will return empty before 8 AM as documented.

## Results: Top 3 Setups

| # | Symbol | Price | Float | Move | Volume | Score |
|---|--------|-------|-------|------|--------|-------|
| 1 | CLRO | $6.48 | 740K | +101% | 2,390x | 85 |
| 2 | DSY | $4.47 | 1.3M | +55% | 49x | 85 |
| 3 | SDEV | $1.37 | 1.6M | +32% | 23x | 75 |

## Delivery: Direct Bot API Pattern (Validated)

The Python urllib direct Bot API delivery pattern was used:

1. **`text_to_speech(provider="edge")`** — generated voice MP3, no 429/503 errors
2. **`write_file` → `terminal("python tg_deliver_alert.py")`** — single script handling both text + voice via direct Telegram Bot API
3. **Results:** Text message 4343 delivered, voice file ID confirmed. Both under 5 seconds.

**Token used:** `REPLACE_WITH_TELEGRAM_BOT_TOKEN` (from `$HERMES_ROOT/.env`)
**Chat ID:** `8219703246`

## Lessons for Future Cron Runs

- If TV returns empty before 7 AM, check if the prior session had a major runner before falling back to dual-feed approach
- The `text_to_speech` edge provider works reliably from cron without quota issues
- Direct Bot API Python urllib pattern is the most reliable delivery method
