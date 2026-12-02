# Watchlist + Re-Entry Alert Pattern

Added to `ruthless-momentum-scalper.py` (July 2026).

## Pattern
When a trade exits (stop loss or eject), the symbol goes on a watchlist with:
- `exit_price`: price at exit
- `alert_at`: exit_price * (1 + REENTRY_ALERT_PCT) — default 10% above exit
- `triggered`: false

Each cycle, `check_watchlist_alerts(symbols, current_prices, state)` checks if any watched symbol has hit the re-entry price. If yes, fires a `WATCHLIST ALERT` Telegram notification with the original exit price and the re-entry target.

## State
```json
{
  "watchlist": {
    "GCTK": {
      "exit_price": 0.80,
      "alert_at": 0.88,
      "alert_pct": 0.10,
      "exit_reason": "stop",
      "exit_time": "2026-07-31T14:25:00-04:00",
      "triggered": false
    }
  }
}
```

## Logic
```python
REENTRY_ALERT_PCT = 0.10  # Alert at 10% above exit

def add_to_watchlist(sym, exit_price, exit_reason, state):
    alert_at = round(exit_price * (1 + REENTRY_ALERT_PCT), 2)
    state["watchlist"][sym] = {
        "exit_price": exit_price,
        "alert_at": alert_at,
        "alert_pct": REENTRY_ALERT_PCT,
        "exit_reason": exit_reason,
        "exit_time": datetime.now(NY_TZ).isoformat(),
        "triggered": False,
    }
```

## Low-Confidence Stop
When `ruffus_filter(sym)` returns signal==0.0 (no pattern data), use `LOW_CONFIDENCE_STOP_PCT = 0.08` instead of `BASE_STOP_PCT`. This gives unknown symbols a tighter leash.

## Entry Decision Flow
```
ruffus_filter(sym)
  ├─ -1.0 → BLOCKED (skip entry)
  ├─  0.0 → LOW CONFIDENCE → 8% stop (tighter)
  └─ +1.0 → GREEN LIGHT → 8% stop (default)
```
