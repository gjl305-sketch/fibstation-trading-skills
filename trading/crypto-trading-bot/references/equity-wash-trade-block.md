# Equity Wash Trade Detection Blocks Stop Placement

**Session**: 2026-06-17 19:30 UTC (15-min cycle)
**Severity**: Critical — prevents mandatory equity stop-loss placement
**Affected Skills**: crypto-trading-bot, momentum-scalping-strategy

## Problem

When an equity position has multiple pending **buy orders**, Alpaca's wash trade detection rejects ANY sell order placement (stop, stop_limit, limit) with:
```
403: "potential wash trade detected"
```

## Root Cause

Alpaca holds shares against ALL active orders (both buy and sell). When buy orders exist and you attempt to place a sell order below the buy prices, the system sees this as a wash trade risk and blocks it.

## Case Study: QURE (2026-06-17 19:30 UTC)

| Metric | Value |
|--------|-------|
| Position | 235 shares @ $47.72 avg entry |
| Current Price | $48.21 (+1.0% P&L) |
| Pending Buy Orders | 28 limit buys at $43-$47 |
| Stop Attempt | $46.31 stop, GTC |
| Result | REJECTED (wash trade detection) |

## Fix Applied

1. **Fetch all open orders** for the symbol
2. **Cancel ALL pending buy orders** via REST API `DELETE /v2/orders/{id}` (batch, 204 responses)
3 responses)
3. **Place stop-loss** at -5% from current price (stop order type) — accepted immediately
4. **Use timestamp-based client_order_id** (`stop-qure-1750180006`) to prevent duplicate ID errors

## Pattern Recognition

**Triggers when**:
- Buy limit order exists AND you try to place sell stop/stop_limit/limit below buy price
- Sell limit order exists AND you try to place buy order above sell price

**Not triggered by**:
- Stop orders on their own (no opposing limit orders)
- Scale-out limit sells ABOVE current market price (they queue as take-profit)

## Mandatory Cycle Checklist Integration

Added to checklist item 7:
- **Check for wash trade blocks** before placing equity stops
- **Cancel all pending buys** on that symbol first
- **Track as recurring pattern** for positions with aggressive scaling-in (like SDOT, QURE)

## Prevention for stock-gapper-trader.py

The scanner places multiple limit buy orders at different price levels (scaling in) but never cleans them up after:
- Position is filled
- Setup invalidates
- Time stop expires

**Required fix**: Implement order cleanup logic in `stock-gapper-trader.py`:
- Cancel stale/unfilled entry orders after position filled
- Cancel orders after setup expiration (e.g., 15-min time stop)
- Track order count per symbol; if >5 pending buys, flag for review

## Related Sessions

- 2026-06-17 14:33 UTC: SDOT wash trade block (20+ buys, stop rejected)
- 2026-06-17 19:30 UTC: QURE wash trade block (28 buys, stop placed after cancel)
- 2026-06-17 10:05 UTC: SDOT oversized stop (5087 qty vs 1382 position) — stale orders from prior cycles