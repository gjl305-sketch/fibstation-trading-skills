# Wolf Scalper Pattern — Pure Top-5 Momentum Rotation

**Added 2026-07-20.** Aggressive momentum scalping: hold only the top 5 biggest % gainers, rotate instantly.

## Rules
1. Scan top 10 biggest % gainers every 30 seconds
2. Hold only top 5 — sell immediately when a position falls out
3. Buy instantly when a new stock enters top 5
4. Scalp rank 6-10 only if rel_vol > 3x
5. 10% hard stop on every trade
6. Ratchet: +8% (lock 5%), +15% (lock 10%), +23% (lock 18%)

## Scanner Payload
```python
payload = {
    "columns": ["name", "close", "change", "volume", "relative_volume_10d_calc",
                "market_cap_basic", "float_shares_outstanding"],
    "filter": [
        {"left": "change", "operation": "greater", "right": 5},
        {"left": "volume", "operation": "greater", "right": 100000},
        {"left": "close", "operation": "greater", "right": 1.0},
        {"left": "is_primary", "operation": "equal", "right": True},
    ],
    "range": [0, 20],
    "sort": {"sortBy": "change", "sortOrder": "desc"},
}
```

## Position Sizing
15% of equity per position, max 5 concurrent.

## Extended Hours
Use limit orders (market orders fail 403 after hours).

## Scripts
- `~/scripts/wolf_scalper.py` — continuous scanner + executor
- `~/scripts/wolf_session.py` — session wrapper (4AM-8PM ET)

## Cron
- `wolf-scalper`: every 30 min, 4AM-8PM ET weekdays
