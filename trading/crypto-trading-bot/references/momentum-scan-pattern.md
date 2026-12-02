# Momentum Scan Pattern (Session 2026-06-11)

## CoinGecko API Call
```bash
curl -s "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=volume_desc&per_page=250&page=1&sparkline=false&price_change_percentage=1h,24h"
```

## Hot Signal Filter (≥3% 1h AND vol/mcap ≥ 0.05)

```python
h1 = c.get('price_change_percentage_1h_in_currency') or 0
v24 = c.get('total_volume', 0) or 0
mcap = c.get('market_cap', 0) or 0
if mcap > 0:
    vol_mcap = v24 / mcap
else:
    vol_mcap = 0

# Hot signal threshold per SKILL.md Configuration
if h1 >= 3.0 and vol_mcap >= 0.05:
    signals.append({
        'symbol': c['symbol'].upper() + 'USD',
        'price': c['current_price'],
        'change_1h': h1,
        'change_24h': c.get('price_change_percentage_24h_in_currency', 0) or 0,
        'volume': v24,
        'vol_mcap': vol_mcap
    })
```

**Note**: The vol/mcap ratio filter is critical — it ensures sufficient liquidity relative to market cap. This is often overlooked in momentum scanners.

## Terminal Implementation
```bash
curl -s "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&price_change_percentage=1h,24h" | python3 -c "
import json,sys
data=json.load(sys.stdin)
for c in data:
    h1 = c.get('price_change_percentage_1h_in_currency') or 0
    v = c.get('total_volume', 0) or 0
    mcap = c.get('market_cap', 0) or 0
    vol_mcap = v / mcap if mcap > 0 else 0
    if h1 >= 3.0 and vol_mcap >= 0.05:
        print(f\"{c['symbol']:8} 1h={h1:>6.2f}% vol/mcap={vol_mcap:.3f}\")
"
```

## Session 2026-06-22 Findings
- GRASSUSD detected as hot signal: +4.83% 1h, vol/mcap 0.095, $26.3M volume
- STOP-LOSS TRIGGERED: DOTUSD at -4.38% (below -3.5% hard stop)
- Existing positions: AAVEUSD (+2.61%), XRPUSD (+0.88%), DOTUSD (stop triggered)

## Pitfall: Momentum Without Liquidity Confirmation
A coin can show 5%+ 1h change but have low volume relative to market cap (vol/mcap < 0.05). These are often thin-float manipulation plays that don't sustain momentum. Always pair price change with volume/mcap filter.