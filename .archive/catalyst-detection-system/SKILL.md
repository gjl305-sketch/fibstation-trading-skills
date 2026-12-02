---
name: catalyst-detection-system
description: Pre-gap catalyst detection using World Monitor RSS, SEC EDGAR, and Alpaca news. Catches catalysts BEFORE they move the stock, not after.
tags: [trading, catalyst, news, worldmonitor, premarket, scanner]
---

# Catalyst Detection System

## Purpose
Catch catalysts BEFORE the gap opens. The edge is in early detection, not post-hoc news recaps.

## Data Sources (Priority Order)
1. **SEC EDGAR filings** (8-Ks, S-1s, 10-Ks) — earliest signals, often hours before mainstream news
2. **World Monitor RSS** (port 3100) — 500+ feeds, finance variant, cross-source correlation
3. **Pre-4AM earnings releases** — gap catalysts before market open
4. **Alpaca news feed** — post-hoc (Benzinga recaps), NOT for early detection

## Alpaca News Limitations
- `since` parameter causes 400 Bad Request — fetch all then filter client-side
- Headlines arrive AFTER the stock has moved
- Mostly analyst ratings (price targets), not high-impact catalysts
- Good for confirmation, NOT for prediction

## World Monitor Setup
- Location: `C:\Users\germi\AppData\Local\hermes\projects\worldmonitor`
- Run: `VITE_VARIANT=finance npx vite --host 0.0.0.0 --port 3100`
- Access: http://127.0.0.1:3100/
- Provides: 500+ RSS feeds, finance radar (29 exchanges), catalyst scoring

## Catalyst Scoring (from premarket_catalyst_scanner.py)
| Tier | Keywords | Score |
|------|----------|-------|
| Tier 1 | FDA approval, buyout, acquisition, merger | 85-95 |
| Tier 2 | Earnings beat, guidance raised, contract award | 65-75 |
| Tier 3 | Clinical data, patent, launch, funding | 45-60 |
| Negative | Investigation, lawsuit, recall, downgrade | -30 to -45 |

## Integration Pattern
```python
# Check catalyst score for a symbol
def check_catalyst(symbol):
    # 1. Check World Monitor RSS (earliest)
    # 2. Check SEC EDGAR (filings)
    # 3. Check Alpaca news (confirmation only)
    # 4. Return combined score + keywords
```

## Cron Schedule
- `premarket-catalyst-scan`: */5 4-9 * * 1-5 (ET) — every 5min premarket
- `system-optimization-loop`: every 6h — includes catalyst check

## Scripts
- `premarket_catalyst_scanner.py` — main scanner
- `news-catalyst-scanner.py` (archived) — legacy version
