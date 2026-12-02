# Lightweight CoinGecko Scoring Pattern

## When to Use
When the main `crypto-trading-bot-scanner.py` output is too minimal (just summary lines) for actionable cron delivery, or when you need quick signal analysis without order execution.

## The Pattern
Write a standalone script that:
1. Fetches CoinGecko top 50 by volume (public API, no auth)
2. Computes composite scores from multiple signals
3. Outputs ranked signals with scores and reasons

## Composite Scoring Formula

| Signal | Threshold | Points |
|--------|-----------|--------|
| High volume | > $1B 24h | +25 |
| 1h momentum | > 2% | +30 |
| 1h momentum | > 1% | +15 |
| 24h trend | > 3% | +20 |
| 24h trend | > 1% | +10 |
| MACD bullish crossover | From sparkline | +25 |
| MACD bullish | From sparkline | +10 |

- **Score ≥ 40**: Notable signal (report)
- **Score ≥ 50**: Hot signal (voice alert + Telegram)

## Template Script
See `scripts/fast-crypto-scan.py` for the production implementation.

```python
import json, urllib.request, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coingecko_cache import cached_get

url = 'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=volume_desc&per_page=50&page=1&sparkline=true&price_change_percentage=1h,24h'
data = cached_get(url, ttl=60, timeout=15)

# Score each coin, output signals ≥ 40
```

## Key Differences from Bot Scanner
- **No Alpaca dependency** — pure CoinGecko data
- **No order execution** — analysis only
- **No SIGTERM handling needed** — runs once and exits
- **No `hermes_tools` import** — works in cron context
- **Faster** — 2-3 seconds vs 10-30 seconds for full bot scanner
