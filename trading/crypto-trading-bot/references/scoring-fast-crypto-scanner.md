# Scoring Formula for fast-crypto-scanner.py

## Problem
The `fast-crypto-scanner.py` script produces explicit scores, but cron job prompts sometimes reference "score 50+" as a threshold. Understanding the formula helps interpret results.

## Actual Scoring Formula (Script v2 — 2026-06-14)

The script computes a **momentum score** from CoinGecko price changes and volume ratio:

```python
# Price movement component
abs_1h = abs(change_1h)
abs_24h = abs(change_24h)
momentum = (abs_1h * 3) + (abs_24h * 1.5)

# Volume ratio boost (volume / market_cap * 100)
vol_ratio = (volume / market_cap * 100) if market_cap > 0 else 0
if vol_ratio > 5:
    momentum += 15
elif vol_ratio > 3:
    momentum += 10
elif vol_ratio > 1:
    momentum += 5

score = round(momentum, 1)
hot = score >= 50
```

**Interpretation:**
- 1h change is weighted 3×, 24h change weighted 1.5× — short-term momentum dominates
- Volume ratio > 5% of market cap adds 15 pts (significant relative trading activity)
- A coin with -4% 1h, -5% 24h, vol_ratio 3.2% → score = (4×3)+(5×1.5)+10 = 29.5
- A coin with -1.7% 1h, -4.8% 24h, vol_ratio 3.8% → score = (1.7×3)+(4.8×1.5)+10 = 22.4
- Threshold 50 = strong momentum + volume confirmation (rare in quiet markets)

**Observed thresholds (2026-06-14):**
- Score 20-25 = warm (broadly bearish market, top movers all declining)
- Score 50+ = hot (strong directional move with volume — requires 1h >5% or 24h >10% with volume spike)
- In quiet/bearish markets, scores top out around 23-24

## Execution Pattern

**⚠️ CRITICAL: `fast-crypto-scanner.py` imports `hermes_tools` which is NOT available in cron jobs.**

The script uses `from hermes_tools import terminal` to fetch CoinGecko data. This only works inside `execute_code`, which is blocked in cron. To run this scanner in cron:

**Option A (recommended):** Rewrite to use `urllib.request` directly:
```python
import urllib.request, json
url = "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=bitcoin,ethereum,...&price_change_percentage=1h,24h"
resp = urllib.request.urlopen(url, timeout=15)
data = json.loads(resp.read())
# ... scoring logic ...
```

**Option B:** Use `terminal()` to `curl` the API, save to file, then run processing script separately (the workaround from session 2026-06-14):
```bash
curl -s "https://api.coingecko.com/api/v3/coins/markets?..." > /tmp/crypto_data.json
python3 /tmp/process_scanner.py
```

**Option C:** Use the existing `coingecko_cache.py` module which wraps urllib and handles rate limits.

## Score Thresholds

| Score Range | Interpretation |
|-------------|----------------|
| 0-15 | Quiet — no meaningful signal |
| 15-30 | Warm — some movement but not actionable |
| 30-50 | Moderate — monitor, don't chase |
| 50-100 | Hot — worth alerting, momentum + volume aligned |
| 100+ | Very strong — rare, likely news-driven |

## Related: No Hot Signals = Market Quiet

When all scores are below 50 (common in bearish/weekend markets), the scanner correctly identifies "no significant momentum signals." Top movers may still be declining (bearish), but without enough velocity or volume to trigger hot thresholds. This is expected behavior, not a scanner failure.
