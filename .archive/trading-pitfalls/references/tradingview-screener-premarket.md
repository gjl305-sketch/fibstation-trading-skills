# TradingView Screener — Pre-Market & Extended Hours Data

## API Endpoint

```
POST https://scanner.tradingview.com/america/scan
```

No auth required. Works 24/7 including pre-market, after-hours, and weekends (returns last trading day's data when markets closed).

## Full Payload (pre-market gainers)

```python
payload = {
    "columns": ["name", "close", "change", "change_abs", "volume",
                "Recommend.All", "average_volume_10d_calc"],
    "filter": [
        {"left": "change", "operation": "greater", "right": 5},
        {"left": "close", "operation": "greater", "right": 0.50},
        {"left": "volume", "operation": "greater", "right": 50000},
        {"left": "is_primary", "operation": "equal", "right": True},
    ],
    "options": {"lang": "en"},
    "range": [0, 20],
    "sort": {"sortBy": "change", "sortOrder": "desc"},
    "symbols": {"query": {"types": ["stock"]}, "tickers": []},
    "markets": ["america"],
}
```

## Response Format

```json
{
  "totalCount": 36,
  "data": [
    {
      "d": ["STAK", 9.27, 602.27, 7.95, 67077329, 0.5, 16350000]
    }
  ]
}
```

Column mapping (index → name):
- 0: `name` (ticker symbol)
- 1: `close` (current price)
- 2: `change` (percent change)
- 3: `change_abs` (absolute change)
- 4: `volume` (current volume)
- 5: `Recommend.All` (TradingView recommendation score)
- 6: `average_volume_10d_calc` (10-day average volume)

Relative volume: `volume / average_volume_10d_calc`

## Filter Tuning

| Goal | Filter |
|------|--------|
| Min price | `{"left": "close", "operation": "greater", "right": 0.50}` |
| Min change % | `{"left": "change", "operation": "greater", "right": 10}` |
| Min volume | `{"left": "volume", "operation": "greater", "right": 50000}` |
| US only | `"markets": ["america"]` |
| Primary only | `{"left": "is_primary", "operation": "equal", "right": True}` |
| Exclude OTC | `{"left": "exchange", "operation": "in_range", "right": ["AMEX", "NASDAQ", "NYSE"]}` |

## Comparison with Other Sources

| Source | Pre-Market | Auth | Rate Limit | Freshness |
|--------|-----------|------|------------|-----------|
| TradingView | ✅ 24/7 | None | ~100 req/min | Real-time |
| Alpaca screener | ❌ Regular hours only | API key | 200 req/min | Regular hours only |
| Moomoo rank | ✅ Pre-market | OpenD | Depends on version | Real-time |
| yfinance | ✅ Pre-market | None | ~2000 req/hr | 15min delayed |

## Integration Pattern (Fib Station)

Fallback chain in `hermes_bridge_ext.py`:
1. Moomoo poller file (`cron/moomoo_movers.json`) — live if <3min old
2. TradingView screener — works 24/7
3. Alpaca screener — regular hours only (fallback of last resort)
