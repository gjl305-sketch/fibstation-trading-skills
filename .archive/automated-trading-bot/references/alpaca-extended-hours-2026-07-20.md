# Alpaca Extended Hours Trading & SSE Limitations

**Date:** 2026-07-20
**Session:** Wolf momentum scalper deployment

## Problem 1: Market Orders Fail During Extended Hours

Market orders return `403 Forbidden` when market is closed (before 9:30AM ET or after 4PM ET). Alpaca only accepts limit orders outside regular trading hours.

### Error
```json
{"message": "forbidden"}
```

### Fix
Use limit orders with 1% buffer:
```python
def place_limit_order(symbol, qty, side, price):
    data = {
        "symbol": symbol,
        "qty": str(qty),
        "side": side,
        "type": "limit",
        "limit_price": str(round(price, 2)),
        "time_in_force": "day",
    }
    return api_post(f"{ALPACA_TRADE}/v2/orders", data)

# For sells: 1% below current price
limit_price = round(current_price * 0.99, 2)

# For buys: 1% above current price
limit_price = round(current_price * 1.01, 2)
```

### Verification
```bash
curl -s -H "APCA-API-KEY-ID: KEY" -H "APCA-API-SECRET-KEY: SECRET" \
  "https://paper-api.alpaca.markets/v2/orders" \
  -d '{"symbol":"SPY","qty":"1","side":"buy","type":"limit","limit_price":"100","time_in_force":"day"}'
```
Should return order with status "new" (not 403).

## Problem 2: SSE Events Endpoint Returns 404

The `/v2/events/activities` and `/v2beta1/events/activities` SSE endpoints return 404 on paper accounts. Real-time fill monitoring must use polling.

### Error
```json
{"message":"Not Found"}
```

### Fix
Poll closed orders every 5 seconds:
```python
def get_recent_fills(seconds_back=10):
    orders = api_get(f"{ALPACA_TRADE}/v2/orders?status=closed")
    if not orders:
        return []
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=seconds_back)).isoformat()
    return [o for o in orders if o.get("filled_at", "") > cutoff]
```

### Verification
```bash
curl -s -H "APCA-API-KEY-ID: KEY" -H "APCA-API-SECRET-KEY: SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=closed&limit=5"
```
Should return array of closed orders with `filled_at` timestamps.

## Problem 3: Existing Orders Block New Orders

When an order is already open for a symbol (e.g., a market sell stuck during closed hours), new orders for that symbol fail with 403 and `held_for_orders` message.

### Error
```json
{
  "available": "0",
  "code": 40310000,
  "existing_qty": "50",
  "held_for_orders": "50",
  "message": "insufficient qty available for order"
}
```

### Fix
Cancel all open orders before placing new ones:
```python
def cancel_all_orders():
    api_delete(f"{ALPACA_TRADE}/v2/orders")
```

### Verification
```bash
curl -s -H "APCA-API-KEY-ID: KEY" -H "APCA-API-SECRET-KEY: SECRET" \
  "https://paper-api.alpaca.markets/v2/orders"
```
Should return empty array `[]` after cancel.

## Trading Hours Reference
- Regular: 9:30AM - 4:00PM ET (market + limit orders)
- Pre-market: 4:00AM - 9:30AM ET (limit orders only)
- Extended: 4:00PM - 8:00PM ET (limit orders only)
- Weekend: Closed (crypto trades 24/7 on Alpaca)
