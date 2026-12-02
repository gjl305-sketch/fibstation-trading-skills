# Emergency Sell Resolution Pattern (2026-06-23)

## Incident
DOT/USD position at -11.01% P&L with scale-out limit sells at $1.11 and $1.06 (both above market $0.90). No stop protection.

## Resolution Steps

### 1. Diagnosis
```bash
# Check position status
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/positions/DOTUSD"

# Check for stop orders
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=DOT/USD"
```

Result: 2 limit sell orders found, both above market price, `qty_available=0` due to pending orders.

### 2. Bulk Cancel Pending Orders
```bash
curl -X DELETE -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?symbols=DOT/USD"
```

Result: Both orders canceled (HTTP 200).

### 3. Verify Quantity Available
```bash
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/positions/DOTUSD" | jq '.qty_available'
# Returns: "338.09"
```

### 4. Place Market Sell
```bash
curl -X POST -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"DOT/USD","qty":"338.09","side":"sell","type":"market","time_in_force":"gtc"}' \
  "https://paper-api.alpaca.markets/v2/orders"
```

Result: Order filled immediately, position closed.

## Key Learnings
1. Scale-out limit sells provide NO downside protection - they only trigger for profit-taking
2. Symbol format matters: Use `DOT/USD` (with slash) for API calls, `DOTUSD` for positions endpoint
3. When `qty_available=0`, check for pending orders before attempting to sell
4. Bulk order cancel is faster than individual cancellation when multiple orders exist