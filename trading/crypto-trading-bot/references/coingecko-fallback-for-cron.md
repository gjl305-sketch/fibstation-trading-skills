# CoinGecko API Fallback for Cron Jobs (No Alpaca Credentials)

## Problem
The `fast-crypto-scanner.py` script requires `APCA_API_KEY_ID` environment variable and uses Alpaca Market Data API. When credentials are unavailable (cron environment, fresh install, etc.), the script exits with error.

## Solution: urllib-based CoinGecko API

For cron jobs without Alpaca credentials, use this self-contained pattern:

```python
import json, urllib.request
from datetime import datetime, timezone

def fetch_coingecko_market_data():
    url = 'https://api.coingecko.com/api/v3/coins/markets'
    params = {'vs_currency': 'usd', 'order': 'volume_desc', 'per_page': 50, 
              'page': 1, 'price_change_percentage': '1h,24h'}
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{url}?{qs}")
    req.add_header('User-Agent', 'Mozilla/5.0')
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())

# Scoring (momentum-focused)
for c in coins:
    pc1h = c.get('price_change_percentage_1h_in_currency') or 0
    pc24h = c.get('price_change_percentage_24h_in_currency') or 0
    vol_ratio = (c.get('total_volume', 0) / (c.get('market_cap', 1) or 1)) * 100
    
    score = 0
    if abs(pc1h) >= 5: score += 30
    elif abs(pc1h) >= 3: score += 20
    
    if abs(pc24h) >= 20: score += 40
    elif abs(pc24h) >= 10: score += 30
    
    if vol_ratio > 5: score += 15
    elif vol_ratio > 3: score += 10
    
    if pc1h > 0: score += 5
```

## Key Field Names (CoinGecko v3 API)
- `price_change_percentage_1h_in_currency` — 1h change (may be None)
- `price_change_percentage_24h_in_currency` — 24h change
- `current_price`, `total_volume`, `market_cap` — standard fields

## Difference from Documented Scoring
The documented scoring in `scoring-fast-crypto-scanner.md` uses `momentum = (abs_1h * 3) + (abs_24h * 1.5) + volume_bonus`. The actual script uses point-based thresholds. This CoinGecko fallback uses point-based matching the script's behavior.

## Delivery Pattern
When hot signals found (score ≥50):
1. Generate voice via `text_to_speech`
2. Send both text+voice via `telegram-deliver.py --text "..." --voice /path/to/audio.mp3`

When no hot signals:
1. Text-only delivery (no voice generation needed)