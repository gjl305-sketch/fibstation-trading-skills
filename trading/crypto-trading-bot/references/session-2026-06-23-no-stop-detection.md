# Session 2026-06-23 No-Stop Detection Pattern

## Finding

Recent scan showed positions at risk without stop protection:
- AAVEUSD: -2.7% P&L, NO stop orders active
- XRPUSD: -3.6% P&L, NO stop orders active

## Missing Logic

The `crypto_cycle_scan.py` position protection check (lines 189-196) only warns at -5% threshold:

```python
if pnl_pct < -0.05:
    print(f"  ⚠️ {p['symbol']} P&L {pnl_pct*100:.1f}% — approaching stop zone")
```

It does NOT check whether stop orders exist on the position, missing the critical pattern:
- Positions between -2% and -5% without stop orders = HIGH RISK
- These will likely breach -8% hard stop before the next scan cycle

## Required Enhancement

Add stop order verification to the protection check:

```python
# Get open orders for this symbol to check stop protection
symbol_orders = [o for o in orders if o.get('symbol') == p['symbol']]
sell_orders_count = len([o for o in symbol_orders if o.get('side') == 'sell'])

if pnl_pct < -0.05:
    if sell_orders_count == 0:
        print(f"  ⚠️ {p['symbol']} P&L {pnl_pct*100:.1f}% — UNPROTECTED!")
    else:
        print(f"  ⚠️ {p['symbol']} P&L {pnl_pct*100:.1f}% — {sell_orders_count} sell orders linked")
elif pnl_pct < -0.02 and sell_orders_count == 0:
    print(f"  🟡 {p['symbol']} P&L {pnl_pct*100:.1f}% — consider stop placement")
```

## Action Items

1. **Immediate**: Run `curl -s ... /v2/orders?status=open` to check for pending stop orders
2. **Voice Alert**: For positions >3% with no stop orders, generate warning voice
3. **Entry Blocking**: Positions without stops block new entries (risk management rule)