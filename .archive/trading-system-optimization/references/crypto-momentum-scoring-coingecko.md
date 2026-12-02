# Crypto Momentum Scoring — CoinGecko Pattern

## Algorithm Source
Used in `crypto-trading-bot` skill: CoinGecko-based momentum scanning with Alpaca tradeability verification.

## Scoring Components (0-100 Total)

| Component | Max Points | Criteria |
|-----------|------------|----------|
| 1h Momentum | 40 | `≥5%` = 40, `≥3%` = 30, `≥2%` = 22, `≥1%` = 15, `≥0.5%` = 8 |
| Volume Surge | 20 | `≥3x` = 20, `≥2x` = 14, `≥1.5x` = 8, `≥1.2x` = 4 (relative to 20d avg) |
| 24h Context | 15 | `≥10%` = 15, `≥5%` = 10, `≥3%` = 6 |
| Direction Bias | 5 | Positive 1h momentum gets +5 |

## Hot Signal Threshold
- **Hot**: Score ≥ 50 AND vol/mcap ratio ≥ 0.05
- **Warm**: Score 30-49 AND vol/mcap ratio ≥ 0.05

## Implementation (Verified 2026-06-22)
```python
import urllib.request, json

def score_crypto_signal(coin_data):
    pct_1h = coin_data.get('price_change_percentage_1h_in_currency') or 0
    pct_24h = coin_data.get('price_change_percentage_24h_in_currency') or 0
    vol = coin_data.get('total_volume') or 0
    mcap = coin_data.get('market_cap') or 0
    vol_mcap = vol / mcap if mcap > 0 else 0
    
    score = 0
    
    # 1h momentum (40 pts max)
    if pct_1h >= 5: score += 40
    elif pct_1h >= 3: score += 30
    elif pct_1h >= 2: score += 22
    elif pct_1h >= 1: score += 15
    elif pct_1h >= 0.5: score += 8
    
    # Volume surge (20 pts max) - using vol/mcap as proxy
    if vol_mcap >= 3: score += 20
    elif vol_mcap >= 2: score += 14
    elif vol_mcap >= 1.5: score += 8
    elif vol_mcap >= 1.2: score += 4
    
    # 24h context (15 pts max)
    if pct_24h >= 10: score += 15
    elif pct_24h >= 5: score += 10
    elif pct_24h >= 3: score += 6
    
    # Direction bias (5 pts)
    if pct_1h > 0: score += 5
    
    return score, vol_mcap
```

## Critical Validation Step
After scoring, ALWAYS check Alpaca availability:

```python
def verify_tradeable(symbol):
    """Check if crypto pair exists on Alpaca"""
    # Alpaca uses FX-format: DOT/USD, AAVE/USD, etc.
    cg_to_alpaca = {
        'polkadot': 'DOT/USD',
        'aave': 'AAVE/USD',
        'ripple': 'XRP/USD'
    }
    
    url = f"https://data.alpaca.markets/v1beta3/crypto/us/snapshots?symbols={cg_to_alpaca.get(symbol)}"
    resp = urllib.request.urlopen(url)  # with auth headers
    data = json.loads(resp.read())
    
    # If snapshots empty, pair not available
    return data.get('snapshots', {}).get(cg_to_alpaca.get(symbol), {}).get('latest', {}).get('p', 0) > 0
```

## Session Finding (2026-06-22)
- BTW scored 50 (met hot threshold)
- **BTW/USD NOT available on Alpaca** — informational signal only
- This pattern (hot signal but no tradeability) occurs regularly with smaller altcoins