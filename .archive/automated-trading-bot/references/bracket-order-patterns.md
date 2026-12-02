# Bracket Order Execution Patterns (Alpaca Paper Trading)

## Why Bracket Orders?
Alpaca rejects simple stop orders when an opposite-side limit order exists on the same symbol:
```
403: "potential wash trade detected. use complex orders. opposite side limit order exists."
```
Bracket orders (`order_class="bracket"`) combine entry + take_profit + stop_loss in one atomic request, avoiding this conflict.

## Valid Bracket Order Structure (mcp_alpaca_place_stock_order)
```json
{
  "symbol": "BCDA",
  "side": "buy",
  "type": "limit",
  "limit_price": "1.44",
  "qty": "3800",
  "order_class": "bracket",
  "take_profit_limit_price": "1.51",
  "stop_loss_stop_price": "1.37",
  "time_in_force": "day"
}
```

## Price Validation Rules
| Parameter | Constraint | Error if violated |
|-----------|------------|-------------------|
| `take_profit_limit_price` | Must be valid penny increment (no sub-penny) | 422: "sub-penny increment does not fulfill minimum pricing criteria" |
| `stop_loss_stop_price` | Must be valid penny increment | 422: similar |
| `limit_price` | Must be valid penny increment | 422: similar |

**Correct**: `1.51`, `1.37`  
**Rejected**: `1.512`, `1.368`

## Observed Behavior (2026-06-05)
- **Fill price**: $1.37 (better than $1.44 limit — filled on dip)
- **Stop trigger**: $1.36 (stop at $1.37 triggered on next tick)
- **TP leg**: Canceled automatically when stop filled
- **Net result**: Quick scalp, -$38 (0.7% loss)

## Critical Buffer Calculation
The stop_loss at $1.37 was too close to the fill price $1.37. Need buffer:
```
# Conservative approach
stop_loss = max(round(limit_price * 0.95, 2), limit_price - 0.03)

# For limit_price=1.44:
# round(1.44 * 0.95, 2) = 1.37
# limit_price - 0.03 = 1.41
# max = 1.41  ← Use this (3¢ buffer)
```

## Re-entry on Same Symbol
Bracket orders work for re-entries because no opposite-side limit exists:
- Existing position: 76 shares BCDA (no open buy limit)
- New bracket: 3800 shares BCDA → filled, stop/TP activated
- No wash trade conflict since existing position isn't an "order"

## Re-entry with Active Stop: Use OTO Orders
When adding to a position that **already has a protective stop order**, bracket orders work but OTO is cleaner for simple entry+stop (no take profit needed):
- Existing position: 2500 shares RMSG + stop at $2.04
- New OTO: 2500 shares RMSG @ $2.15 limit + stop @ $2.04 → accepted
- Combined position: 5000 shares fully protected at $2.04

## Workflow for New Positions
1. Check `mcp_alpaca_get_orders` for opposite-side limits on symbol
2. If found: cancel them first, OR use bracket order
3. If no opposite limits: bracket order is cleanest
4. Always verify fill price vs stop buffer before submitting

## Workflow for Re-Entries/Add-Ons (Existing Position + Active Stop)
1. Check `mcp_alpaca_get_orders status=open symbols=SYMBOL`
2. **Cancel stale/unfilled entry orders** (old brackets, limits below current price) — they block new orders
3. Place OTO order with limit buy + stop loss
4. **Wait for OTO parent to fill** before placing scale-out limit sells (held-for-orders → qty_available=0)

## For Existing Positions Needing Stops
```bash
# Cancel existing stop
mcp_alpaca_cancel_order_by_id order_id=<id>

# Place new stop (simple stop order, not bracket)
mcp_alpaca_place_stock_order symbol=BCDA side=sell type=stop stop_price=1.30 qty=19
```