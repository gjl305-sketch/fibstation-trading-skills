# Alpaca Extended Hours 403 Pitfall

**Added 2026-07-20.** Market orders fail with 403 Forbidden outside regular hours.

## Symptom
```
HTTP Error 403: Forbidden
```
On any `POST /v2/orders` with `type: "market"` when called outside 9:30 AM - 4:00 PM ET.

## Root Cause
Alpaca paper accounts only accept market orders during regular trading hours (9:30 AM - 4:00 PM ET). Extended hours (4:00 PM - 8:00 PM ET) and pre-market (4:00 AM - 9:30 AM ET) require limit orders.

## Fix
```python
def place_order(symbol, qty, side, order_type="market", limit_price=None):
    data = {
        "symbol": symbol,
        "qty": str(qty),
        "side": side,
        "type": order_type,
        "time_in_force": "day",
    }
    if limit_price:
        data["limit_price"] = str(limit_price)
    return api_post(f"{ALPACA_TRADE}/v2/orders", data)

# During extended hours:
limit_price = round(current_price * 0.99, 2)  # 1% below current
place_order("SYM", 100, "sell", order_type="limit", limit_price=limit_price)
```

## Fill Window
- Premarket orders: 4:00 AM - 9:30 AM ET only
- After-hours orders: 4:00 PM - 8:00 PM ET only
- Overnight unfilled orders expire at 9:30 AM ET

## Verification
```bash
curl -s -X POST "https://paper-api.alpaca.markets/v2/orders" \
  -H "APCA-API-KEY-ID: $KEY" \
  -H "APCA-API-SECRET-KEY: $SECRET" \
  -d '{"symbol":"SPY","qty":"1","side":"buy","type":"limit","limit_price":"100","time_in_force":"day"}'
# Should return 200 with order ID, not 403
```
