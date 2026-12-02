# Limit Orders Only + Session-Dependent Exit Logic (2026-07-23)

## User Correction: NO Market Orders
User explicitly: "limit orders because market is not allowed" and "momentum scalping does not do shorts and we never hold overnight so thats all wrong"

**Rule: ALL orders are limit orders. No exceptions.**

### Exit (Session-Dependent)

| Session | Exit Order Type | How It Works |
|---------|----------------|--------------|
| **Extended hours** (4-9:30 AM, 4-8 PM ET) | Limit sell at stop price | `extended_hours: true`, `type: "limit"`. No stops/trails/brackets work in extended hours on Alpaca. |
| **Regular hours** (9:30 AM - 4 PM ET) | Native `trailing_stop` | `type: "trailing_stop"`, `trail_percent: "3.0"`, `time_in_force: "gtc"`. Broker manages the trail automatically. |

### Alpaca Order Types (Equity, verified 2026-07-23)
- `limit` — works in all sessions with `extended_hours: true`
- `stop` / `stop_limit` / `trailing_stop` — regular hours only (rejected in extended hours)
- `market` — regular hours only, NOT ALLOWED by user policy

### Moomoo Order Types (SIMULATE)
- `OrderType.NORMAL` (limit) — works with `fill_outside_rth=True`
- `OrderType.TRAILING_STOP` — takes `trail_type=TrailType.PERCENTAGE`, `trail_value=3.0`

## Cron Intervals (User-Corrected)
- **Scalper cron:** 3 minutes (NOT 2 minutes)
- **REST poll fallback:** 60 seconds (NOT 10 seconds)
- **Event-driven preferred:** Subscribe to Alpaca WS + Moomoo push. REST is fallback.

## Forced Flatten in Pre-Market
`DELETE /v2/positions/{symbol}` places a market order → rejected during pre-market.
Fix: cancel ALL orders first, wait 2s, place limit sells with `extended_hours: true`.

## Short Positions Consume All Buying Power
~50% of short value as margin. $83K short = $0 BP. LONG-ONLY only.
