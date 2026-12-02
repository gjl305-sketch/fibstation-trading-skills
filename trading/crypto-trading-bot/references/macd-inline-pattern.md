# MACD Inline Pattern (Session 2026-06-11)

## Terminal-Compatible MACD(6,13,5) — No External Libraries

```python
# Works in one-liner python3 without numpy/talib
fast, slow, signal = 6, 13, 5
ema_f = closes[0]
ema_s = closes[0]
macds = []

for i, c in enumerate(closes[1:], 1):
    ema_f = c * (2/(fast+1)) + ema_f * (1 - 2/(fast+1))
    ema_s = c * (2/(slow+1)) + ema_s * (1 - 2/(slow+1))
    macds.append(ema_f - ema_s)

sigs = [macds[0]]
for m in macds[1:]:
    sigs.append(m * (2/(signal+1)) + sigs[-1] * (1 - 2/(signal+1)))

# Latest values
macd_line = macds[-1]
signal_line = sigs[-1]
histogram = macd_line - signal_line
cross_up = macds[-2] <= sigs[-2] and macd_line > signal_line
cross_down = macds[-2] >= sigs[-2] and macd_line < signal_line
```

## Alpaca Crypto Bars Endpoint (1h)
```bash
curl -s "https://data.alpaca.markets/v1beta3/crypto/us/bars?symbols=AAVE%2FUSD&timeframe=1Hour&limit=30&start=2026-06-08T00:00:00Z" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET"
```

## Full Terminal Pipeline (2026-06-11)
```bash
curl -s "..." | python3 -c "
import json,sys
data=json.load(sys.stdin)
bars=data.get('bars',{}).get('AAVE/USD',[])
closes=[b['c'] for b in bars]
vols=[b['v'] for b in bars]
# MACD(6,13,5) computed inline (see formula above)
vol_ratio = sum(vols[-5:])/sum(vols) if sum(vols) > 0 else 0
print(f'AAVE/USD: price={closes[-1]:.4f}, MACD={macds[-1]:.4f}, cross_up={cross_up}, vol_ratio={vol_ratio:.2f}')
"
```

## Results (2026-06-11)
- AAVE/USD: MACD bullish cross detected, hist=+0.02
- DOT/USD: Flat MACD, sideway
- XRP/USD: Flat MACD, low volatility