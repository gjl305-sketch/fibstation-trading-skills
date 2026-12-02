# Scale-Out Quantity Validation Pattern (Session 2026-06-22)

## Problem
When reviewing positions in a 15-minute cycle, scale-out orders may have incorrect quantities that:
1. Sum to 100% instead of 80% (risk of over-liquidation)
2. Have wrong percentages (30% order shows 60% of position)
3. Are completely missing for a position

## Detection Pattern

```python
# From terminal Python script (run via cron-safe file execution)
import json

positions = get_positions()
orders = get_open_orders()

crypto_pos = [p for p in positions if p.get('exchange') == 'CRYPTO']
scale_outs = [o for o in orders if 'scaleout' in o.get('client_order_id', '').lower()]

for p in crypto_pos:
    sym = p['symbol']
    qty = float(p['qty'])
    scale_qty = sum(float(o['qty']) for o in scale_outs if o['symbol'] == sym)
    pct = (scale_qty / qty * 100) if qty > 0 else 0
    
    # Flag when NOT ~80%
    if abs(pct - 80) > 5:
        print(f"{sym}: ⚠️ {pct:.1f}% (expected ~80%)")
    else:
        print(f"{sym}: ✅ {pct:.1f}%")
```

## Current Cycle Results (Jun 22, 2026)

| Symbol | Scaled Qty | Position Qty | Percentage | Status |
|--------|------------|--------------|------------|--------|
| AAVEUSD | 21.76 | 27.20 | 80.0% | ✅ Correct |
| DOTUSD | 422.61 | 422.61 | 100.0% | ⚠️ Oversold risk |
| XRPUSD | 0.28 | 0.35 | 80.0% | ✅ Correct |

## Action Items
- DOT orders sum to 100% → CANCEL excess order to maintain 20% trail
- Verify AAVE/XRP still have correct quantities after any corrections
- Document in cycle report any scale-out fixes made

## Fix Procedure
```python
# Cancel oversized scale-out (keep 80% total)
# For DOT: cancel one order to get back to 80% scale-out target

# Verify each position has exactly 2 scale-out orders:
# - 50% order (primary profit target)
# - 30% order (secondary target, 15% above entry)
# Remaining 20% protected by stop monitor
```