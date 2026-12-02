# CoinGecko API Format Evolution

## Session 2026-06-21 Observation

The CoinGecko `/coins/markets` endpoint format changed between API versions.

### June 2026 Format (Current)
```json
{
  "price_change_percentage_1h_in_currency": -0.352,
  "price_change_percentage_24h_in_currency": -1.385
}
```

### Earlier Expected Format
```json
{
  "price_change_percentage": [1h_change, 24h_change]
}
```

## Code Pattern (Updated)

```python
# ❌ OLD — fails (price_change_percentage is null)
gainers = sorted([c for c in data if c.get('price_change_percentage')], \
                 key=lambda x: x['price_change_percentage'][0] if x['price_change_percentage'] else 0,\
                 reverse=True)

# ✅ NEW — works (individual percentage fields with safe fallback)
gainers = sorted([c for c in data if c.get('price_change_percentage_1h_in_currency')], \
                 key=lambda x: x['price_change_percentage_1h_in_currency'] or 0,
                 reverse=True)
```

## Session 2026-06-23 Observation
When querying CoinGecko with `price_change_percentage=1h,24h`, the response shows:
```json
"price_change_percentage": null
```
NOT a dict or list. The individual fields (`price_change_percentage_1h_in_currency`, `price_change_percentage_24h_in_currency`) must be accessed directly with `or 0` fallback to handle None values.

## Fields Available
- `price_change_percentage_1h_in_currency` — 1-hour change
- `price_change_percentage_24h_in_currency` — 24-hour change
- `price_change_percentage_24h` — alternative 24h field (may differ slightly from `...in_currency`)

## Impact
Any scanner using CoinGecko must check field availability dynamically or use the individual percentage fields.