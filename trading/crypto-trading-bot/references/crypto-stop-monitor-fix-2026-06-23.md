# Crypto Stop Monitor Fix - 2026-06-23

## Problem
DOTUSD hit -10.53% P&L but had no active stop orders. The crypto-stop-monitor.py places `stop_limit` orders which Alpaca rejects for crypto with `422 invalid order type for crypto order`.

## Emergency Fix Workflow
When a crypto position exceeds -8% hard stop with no protection:

1. **Check available qty** - Positions with pending buy orders have reduced `qty_available`

2. **Place market sell for available quantity only** - Use `"type": "market"` not `"stop_limit"`

3. **Cancel conflicting buy orders** if needed to free remaining shares

## Root Cause
The `place_stop_loss()` function uses `"type": "stop_limit"` which fails for crypto.

## Prevention
Update the script to use market orders for crypto position exits.