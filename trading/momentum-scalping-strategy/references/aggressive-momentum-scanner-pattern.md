# Aggressive Momentum Scanner Pattern

## When to Use
When user wants pure momentum plays with no risk management constraints.

## Approach
1. **No filters except price/volume** — fetch top % gainers, sort by change DESC
2. **Top 5 = priority** — if it's top 5 gainer with volume, it's a play
3. **No stops, no lecturing** — user controls exit timing
4. **Continuous monitoring** — check every minute for momentum death/reversal

## Scripts Created

### aggressive-momentum-scanner.py
Primary scanner. TradingView `/america/scan` endpoint. Sorted by % change. No float/catalyst gating.

```bash
python3 aggressive-momentum-scanner.py
```

### continuous-momentum-watch.py  
State-aware scanner. Tracks which runners were in top 5. Alerts on:
- NEW runners entering top 5
- Existing runners STILL holding top 5 (staying hot)

Uses state file at `data/aggressive-momentum-state.json`.

### runner-tracker.py
1-minute check on currently tracked runners. Alerts on reversals:
- Change < -5% = exit signal
- Volume < 100K = momentum dying

## Key Techniques

### TradingView Screener Payload
```python
payload = {
    "columns": ["name", "close", "change", "volume", "float_shares_outstanding"],
    "sort": {"sortBy": "change", "sortOrder": "desc"},
    "range": [0, 100],
    "filter": [
        {"left": "type", "operation": "equal", "right": "stock"},
        {"left": "change", "operation": "greater", "right": 5},
    ],
}
```

### Session Detection (ET)
- Before 4 AM: OVERNIGHT
- 4-9 AM: PRE-MARKET
- 9-4 PM: REGULAR
- After 4 PM: AFTER-HOURS

## Integration
Set `aggressive-momentum-watch` cron to `*/1 * * * 1-5` for continuous top-5 monitoring.