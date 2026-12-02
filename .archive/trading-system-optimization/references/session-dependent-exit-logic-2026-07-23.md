# Session-Dependent Exit Logic & No-Market-Orders Rule (2026-07-23)

## User Correction
"limit orders because market is not allowed" — market orders are NEVER allowed on the paper account. Every exit must use limit orders or native trailing_stop.

## The Rule
- **Extended hours (4-9:30 AM, 4-8 PM ET):** Limit sell at stop price with `extended_hours: true`. Stop orders, trailing stops, and brackets are all REJECTED.
- **Regular hours (9:30 AM - 4 PM ET):** Native Alpaca `trailing_stop` with `trail_percent: "3.0"`. Auto-ratchets up.
- **EOD flatten (3:50 PM ET):** Limit sell at 99% of current price. No market orders.

## Alpaca API Constraints (verified from docs 2026-07-23)

### Order Types Available (Equity)
`market`, `limit`, `stop`, `stop_limit`, `trailing_stop`

### Extended Hours Restrictions
`extended_hours: true` ONLY works with `type: "limit"`. Everything else returns 422:
- `stop` → "stop orders are not eligible for extended hours trading"
- `stop_limit` → same
- `trailing_stop` → same
- `bracket` → 403: "bracket orders do not support extended hours trading"

### Native trailing_stop (Paper + Live Equity)
```json
{
  "symbol": "SYM",
  "qty": "100",
  "side": "sell",
  "type": "trailing_stop",
  "trail_percent": "3.00",
  "time_in_force": "gtc"
}
```
- Requires `trail_percent` OR `trail_price` (not both)
- Works on equity only, NOT on crypto
- Auto-ratchets — no manual HWM tracking needed

### WebSocket (Paper)
- Endpoint: `wss://paper-api.alpaca.markets/stream`
- Auth: `{"action":"auth","key":"...","secret":"..."}`
- Subscribe: `{"action":"listen","data":{"streams":["trade_updates"]}}`
- Events: `fill`, `partial_fill`, `canceled`, `expired`, `new`, `rejected`
- Binary frames on paper endpoint (not text)

## Moomoo Trailing Stop (for reference)
- `order_type=OrderType.TRAILING_STOP`
- `trail_type=TrailType.PERCENTAGE`
- `trail_value=3.0` (3%)
- `fill_outside_rth=True` for extended hours
- Only limit orders during 24-hour trading

## Implementation
See `ruthless-momentum-scalper.py` in hermes-trading profile scripts for the full implementation with `place_exit_order()` function that routes to the correct order type based on session.
