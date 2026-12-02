# Alpaca Order Cancellation Pattern

## Problem
When closing positions on Alpaca, the API fails with "insufficient balance" because stop-limit orders lock the quantity. You cannot close a position that has active stop orders.

## Error Message
```
HTTP error 403: Forbidden - {'available': '568.7745', 'balance': '2843.8725', 'code': 40310000, 'message': 'insufficient balance for XRP (requested: 2843.8725, available: 568.7745)', 'symbol': 'USD'}
```

## Solution
1. **Cancel ALL orders first**: `mcp_alpaca_cancel_all_orders`
2. **Wait for rate limit to clear** (~60s after rapid failures)
3. **Then close positions**: `mcp_alpaca_close_position` for each loser

## Session Example (2026-06-09)
- Tried to close 6 crypto losers (XRP, DOT, PEPE, AVAX, SOL, AAVE)
- All failed because stop-limit orders locked the balance
- Cancelled 16 pending orders
- Then successfully sold all 6 positions

## Code Pattern
```python
# Step 1: Cancel all orders
mcp_alpaca_cancel_all_orders()

# Step 2: Wait (if rate limited)
# Alpaca MCP server rate-limits after 3-4 rapid failures

# Step 3: Close positions
for symbol in losers:
    mcp_alpaca_close_position(symbol_or_asset_id=symbol, percentage=100)
```

## Rate Limiting
- After 3-4 failed close_position calls, the MCP server auto-retries in ~60s
- Don't retry rapidly — cancel all first, then sell
