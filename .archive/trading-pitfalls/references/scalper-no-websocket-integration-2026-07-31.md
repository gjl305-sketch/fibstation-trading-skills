# Scalper Has No WebSocket Integration (2026-07-31) — Design Gap

## Symptom
User asked "its supposed to subscribe to account activity ws" — the scalper relies entirely on REST polling to detect fills. Fills happen between cron cycles and are missed.

## Root Cause
`ruthless-momentum-scalper.py` is a REST-only polling script. Zero WebSocket integration:
- No `trade_updates` subscription
- No real-time fill detection
- Places a buy order, then on the NEXT cron cycle (2+ minutes later) tries to check if the fill happened

The scalper's reconcile step calls `ledger_fills_for(order_ids)` which checks a local `trade_ledger.jsonl` file. If the fill wasn't logged there (because it happened between cycles), the position is dropped.

## The Gap
The Fib Station server has `AlpacaAccountStreamAdapter` listening to `trade_updates` WebSocket. The scalper should either:
1. Subscribe to Alpaca account WS directly (add wsclient thread)
2. Have Fib Station push fills to a shared file the scalper reads
3. REST poll for fill status as a fallback (stopgap applied)

## Fix Applied (2026-07-31)
Added fallback REST query to check `GET /v2/orders?status=closed` for filled buy orders matching tracked order IDs. This is a band-aid — the proper fix is WebSocket integration.

```python
if not fills:
    all_orders = get_orders(ALPACA_API_KEY, ALPACA_SECRET_KEY, "closed")
    for o in all_orders:
        if o.get("symbol") == sym and o.get("status") == "filled" and o.get("side") == "buy":
            oid = o.get("id", "")
            if oid and oid in pos_info.get("our_order_ids", []):
                fill_price = float(o.get("filled_avg_price", 0) or 0)
                fill_qty = int(o.get("filled_qty", 0) or 0)
                if fill_price > 0 and fill_qty > 0:
                    log_fill(sym, "buy", fill_qty, fill_price, oid, "alpaca")
                    fills[oid] = {"side": "buy", "price": fill_price, "qty": fill_qty}
```

## Proper Fix Needed
The scalper should subscribe to Alpaca's `trade_updates` WebSocket stream for real-time fill detection. This eliminates the gap between order placement and fill detection.

Reference: `automated-trading-bot` skill, "Live WebSocket Data Feed" section.
