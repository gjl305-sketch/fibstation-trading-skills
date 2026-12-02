# GTC vs DAY Time-In-Force Pattern (2026-06-13)

## Problem
All stop/trail orders placed with `time_in_force: "day"` expire at market close. Positions held overnight or over weekends have ZERO protective orders the next session.

## Real Incident
CUPR position: 5,516 shares at $5.91 entry. No GTC stop in place. Stock dropped to $3.97 (-32.9%, -$10.7K) over multiple days. EOD cleanup placed market sells but couldn't execute until next open.

## Rule

| Order Type | TIF | Rationale |
|-----------|-----|-----------|
| Entry limit buy | `day` | Stale buys at wrong price are dangerous |
| **Protective stop** | **`gtc`** | Must persist until filled or cancelled |
| **Trailing stop** | **`gtc`** | Must persist until filled or cancelled |
| **Breakeven stop** | **`gtc`** | Must persist until filled or cancelled |
| Scale-out limit sell | `day` | Stale sells at old prices are dangerous |
| EOD cleanup market sell | `day` | One-shot, should expire |

## Code Pattern

```python
# CORRECT: GTC for protective orders
api_post("/v2/orders", {
    "symbol": sym, "qty": str(qty), "side": "sell",
    "type": "stop", "stop_price": str(stop_p),
    "time_in_force": "gtc"  # ← persists until filled
})

# WRONG: DAY expires at EOD
api_post("/v2/orders", {
    "symbol": sym, "qty": str(qty), "side": "sell",
    "type": "stop", "stop_price": str(stop_p),
    "time_in_force": "day"  # ← gone at 4 PM
})
```

## Verification
After placing a protective order, check `time_in_force` in the response:
```python
result = api_post("/v2/orders", {...})
assert result.get("time_in_force") == "gtc", "Protective order must be GTC"
```

## Affected Scripts
- `stock-gapper-trader.py` — fixed 2026-06-13
- `sell-off-detector.py` — uses market sells (day is fine)
- `crypto-stop-monitor.py` — alert-only, no orders placed
