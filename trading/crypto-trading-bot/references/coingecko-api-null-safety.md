# CoinGecko API Format Evolution — Safe Field Access

## Problem (Session 2026-06-21)

CoinGecko API response structure can have `null` values for percentage change fields, causing format string errors.

## Pattern (use .get() with defaults)

```python
# Safe access pattern
for coin in data[:20]:
    sym = coin.get('symbol', 'unk').upper() or 'unk'
    price = coin.get('current_price', 0) or 0
    change = coin.get('price_change_percentage_24h_in_currency') or 0
    vol = coin.get('total_volume', 0) or 0
    mcap = coin.get('market_cap', 0) or 0
    
    print(f"{sym}: ${price:.4f} | {change:+.2f}% 24h | Vol=${vol:,.0f}")
```

## Field Names (verified 2026-06-21)

| Field | Description | Always Present? |
|-------|-------------|-----------------|
| `symbol` | Coin symbol | Usually, but can be null |
| `current_price` | USD price | Usually numeric |
| `price_change_percentage_24h_in_currency` | 24h % change | Can be null |
| `total_volume` | USD volume | Usually numeric |
| `market_cap` | USD market cap | Can be null |
| `price_change_percentage_1h_in_currency` | 1h % change | Can be null (added in later API versions) |

## Error Pattern Observed

```
TypeError: unsupported format string passed to NoneType.__format__
```

This occurred when `change = coin.get('price_change_percentage_24h_in_currency')` returned `None` and the format string `{change:+.2f}%` was applied.

## Fix

Always use `or 0` or `.get(field, 0)` pattern to ensure numeric fallback.