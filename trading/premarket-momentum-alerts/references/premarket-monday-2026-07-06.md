# Premarket Scan — Monday July 6, 2026

## Context
- **Date:** Monday July 6, 2026 (first trading day after 3-day weekend)
- **Last trading day:** Thursday July 2 (July 3 = observed holiday, weekend)
- **Scan time:** ~5:14 AM ET (premarket session active)
- **Data source:** Alpaca MCP tools (batch `get_stock_bars` approach)
- **Delivery:** `text_to_speech` (edge provider) → `hermes send --to telegram:8219703246 "MEDIA:path"` — both succeeded in <5s

## Key Finding: `get_market_movers` is STALE on Monday

The `get_market_movers` call returned:
```json
"last_updated": "2026-07-02T23:59:00.225094994Z"
```
This is Thursday's close (Friday never traded). ALL gainers/losers data was from Thursday's session. **Do not use movers data for premarket change calculations when `last_updated` is >12 hours old.**

## Symbols with Premarket Data vs Not

Using `get_stock_bars(start="2026-07-06T04:00:00Z", timeframe="5Min")`:

| Had premarket bars | No premarket bars (free tier) |
|---|---|
| AAPL, AMD, COIN, HOOD, IWM | TSLA, NVDA, PLTR, SOFI, MARA, SPY, QQQ |
| CLRO, CWD (from Friday gainers list) | |

On the free-tier IEX feed, not all symbols return premarket bars. Mega-caps like TSLA, NVDA, and SPY/QQQ were absent.

## Results: 3 Quality Setups

### 1. CLRO ($7.37) — TOP PICK
- **Premarket: +13.7%** from Friday close ($6.48)
- **Catalyst:** Friday circuit breaker halt at +79%, finished +101%. Massive runner with 88M shares traded Friday. $8.6M market cap = very low float.
- **Volume:** 555K shares in first 15 minutes of premarket
- **Hard to borrow** — short side unavailable
- **Entry: $7.37, Stop: $7.15 (3%), Target: $7.74 (5%), R:R 1.6:1**
- **Pattern:** Friday runner continuation into Monday premarket. This is a classic pattern — stock that had a massive % gain on the last trading day before a weekend/holiday continues momentum when markets reopen.

### 2. AMD ($531.25)
- **Premarket: +2.5%** from Friday close ($518.25)
- **Volume:** 83K shares in 15 min (meaningful for $518 stock)
- Large-cap quality setup for size

### 3. COIN ($169.90)
- **Premarket: +2.7%** from Friday close ($165.48)
- **Catalyst:** Cathie Wood says Bitcoin in "bottoming" process
- Bitcoin-related catalyst also affects HOOD (+1.8%, 100K volume)

## Delivery Method Used (Verified Working)
```
text_to_speech → "Alert! Found N setups. CLRO at 7.37..."
→ edge TTS → C:\Users\germi\AppData\Local\hermes\cache\audio\tts_*.mp3

hermes send --to telegram:8219703246 "MEDIA:C:\path\file.mp3"
→ returned "sent" in <5s

Auto-delivery (HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram)
→ text report delivered via cron auto-delivery
```

**Takeaway:** `hermes send` with explicit chat ID works reliably from cron. No timeout, no lock contention — contrary to earlier findings. The gateway discovery overhead only applies when chat_id is omitted.

## Voice Summary Used
"Alert! Found 3 quality setups. Top pick: CLRO at $7.37, 13.7% move in premarket, massive volume surging. Entry $7.37, stop $7.15, target $7.74. Also watch AMD at $531, up 2.5%, and COIN at $169, up 2.7% with Bitcoin catalyst. Be fast, be decisive."
