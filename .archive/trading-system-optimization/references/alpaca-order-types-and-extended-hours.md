# Alpaca Order Types & Extended Hours Constraints (2026-07-23)

## Order Types (Equity)
| Type | Works in Extended Hours? | Notes |
|------|-------------------------|-------|
| `market` | ❌ NO | Rejected 422 during pre/post-market |
| `limit` | ✅ YES | Must set `extended_hours: true` |
| `stop` | ❌ NO | Rejected 422 during extended hours |
| `stop_limit` | ❌ NO | Rejected 422 during extended hours |
| `trailing_stop` | ❌ NO | Rejected during extended hours (regular hours only) |

## Trailing Stop (Regular Hours Only)
Alpaca has **native** trailing stop orders — no need to manually track HWM in code.

```python
order = {
    "symbol": sym,
    "qty": str(qty),
    "side": "sell",
    "type": "trailing_stop",
    "trail_percent": "3.00",  # 3% trail from high water mark
    "time_in_force": "gtc"
}
# POST /v2/orders
```

- `trail_percent` OR `trail_price` — one required
- `time_in_force: "gtc"` — keeps trail active across sessions
- HWM tracked server-side by Alpaca — no client-side tracking needed
- Works on paper AND live accounts

## Extended Hours: Limit Orders Only
During pre-market (4-9:30 AM ET) and after-hours (4-8 PM ET), ONLY limit orders work.

```python
# Extended hours sell (for stops/exits)
order = {
    "symbol": sym,
    "qty": str(qty),
    "side": "sell",
    "type": "limit",
    "limit_price": str(stop_price),
    "time_in_force": "day",
    "extended_hours": True
}

# Extended hours buy (for entries)
order = {
    "symbol": sym,
    "qty": str(qty),
    "side": "buy",
    "type": "limit",
    "limit_price": str(buy_price),
    "time_in_force": "day",
    "extended_hours": True
}
```

## Session Detection
```python
from datetime import datetime, timezone, timedelta
NY_TZ = timezone(timedelta(hours=-4))  # EDT
now = datetime.now(NY_TZ)
et_minutes = now.hour * 60 + now.minute

PREMARKET_START = 8 * 60       # 8:00 AM ET
MARKET_OPEN = 9 * 60 + 30      # 9:30 AM ET
MARKET_CLOSE = 16 * 60         # 4:00 PM ET

is_extended = et_minutes < MARKET_OPEN or et_minutes >= MARKET_CLOSE
is_premarket = et_minutes >= PREMARKET_START and et_minutes < MARKET_OPEN
is_regular = et_minutes >= MARKET_OPEN and et_minutes < MARKET_CLOSE
```

## Exit Order Strategy by Session

| Session | Stop Type | Implementation |
|---------|-----------|----------------|
| Extended hours (4-9:30, 4-8) | Limit sell at stop price | `type: "limit"`, `extended_hours: true` |
| Regular hours (9:30-4) | Native trailing stop | `type: "trailing_stop"`, `trail_percent: "3.00"` |
| Regular hours (alternative) | Limit sell at stop price | `type: "limit"`, no extended_hours flag |

## Forced Flatten Procedure (Pre-Market)
When positions need closing during extended hours:

1. **Cancel ALL open orders first** — pending orders lock shares (`held_for_orders`)
   ```
   GET /v2/orders?status=open
   DELETE /v2/orders/{id} for each
   ```
2. **Wait 2 seconds** for cancellation to settle
3. **Place limit sell orders** with `extended_hours: true`
   - Sell longs at bid - 2% (ensures fill)
   - Cover shorts at ask + 2% (ensures fill)
4. **Do NOT use DELETE /v2/positions/{symbol}** — that places a market order, rejected in pre-market

## Share-Holding Conflict
Alpaca holds shares against active orders. If a stop loss covers 100% of position, limit sells for the same shares get rejected (403).

**Fix**: Partition exit orders — place scale-out limits FIRST, then stop on remainder.
```
Total: 1000 shares
├── Limit sell 500 @ +5%    (held: 500)
├── Limit sell 300 @ +10%   (held: 300)
└── Stop loss 200 @ -5%     (held: 200, remaining: 0)
```

## Paper Account Notes
- Paper endpoint: `https://paper-api.alpaca.markets`
- Same API shape as live
- `buying_power` shows $0 when margin is fully consumed by positions (especially shorts)
- Shorts consume ~50% of short value as margin requirement
- Canceling orders frees held shares immediately
- Closing positions frees margin after settlement
