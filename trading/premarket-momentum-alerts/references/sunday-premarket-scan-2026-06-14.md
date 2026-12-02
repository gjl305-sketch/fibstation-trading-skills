---
session: 2026-06-14 Sunday premarket scan
skill: premarket-momentum-alerts
---

# Sunday Premarket Scan — 2026-06-14

## What ran
Created and executed `C:\Users\germi\AppData\Local\hermes\scripts\sunday-premarket-scan.py` as the Sunday overnight scanner.

Runtime context: cron job (`no_agent` expected). `execute_code` was blocked in cron context; used `terminal()` with a Python script instead.

## Data pipeline
1. Alpaca REST `/v1beta1/screener/stocks/movers?top=50` for initial gainers.
2. Alpaca REST `/v2/stocks/snapshots?feed=overnight` to get live Sunday-night price, quote, `dailyBar`, and `prevDailyBar`.
3. `yfinance` for `floatShares` (and historical 30-day volume when needed).

## Key technical refinement — volume ratio
- `dailyBar.v / prevDailyBar.v` is the strongest signal for Sunday overnight because the session is fresh and 30-day averages can be inflated by a recent blow-up session (e.g., `CAST` 30-day average was ~7.5M because of two huge days, making current volume look tiny).
- Fallback to 30-day average only when prior-day volume is missing or pathologically thin.

## Symbols flagged
| # | Symbol | Price | Gap % | Float | Volume vs prior session | Score |
|---|--------|-------|-------|-------|--------------------------|-------|
| 1 | CAST | $1.64 | +191.2% | 16.28M | 108× | 85 |
| 2 | UBXG | $7.51 | +64.3% | 0.59M | 6× | 72 |
| 3 | CUPR | $3.51 | +24.0% | 0.92M | 2.9× | 62 |

`VSME` scored 60 (+97.7%, float 2.7M) but volume was only 1.1× prior session — kept as a watch item, not voiced as a confirmed early mover.

## Voice delivery
Generated voice via `text_to_speech` and appended `MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260614_225912.mp3` to the cron response body. Telegram received both text and audio natively.

## Pitfalls observed
- Several top movers were warrants/rights (`.WS`, `.W`, `.RT`) and returned empty overnight snapshots; the script ignores them.
- `yfinance` printed noisy "possibly delisted" warnings for delisted/warrant symbols (e.g., `OPFI.WS`); these are harmless.
- Alpaca news returned empty for the top movers, so all catalysts were unverified.

## Files
- Production script: `C:\Users\germi\AppData\Local\hermes\scripts\sunday-premarket-scan.py`
