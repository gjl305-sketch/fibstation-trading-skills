# DOT Scale-Out Quantity Bug (2026-06-21)

## Symptom
Position: DOTUSD 422.61 tokens, entry $1.015, current $0.97 (-4.6%)

Open scale-out orders:
- `scaleout-dot-30pct`: qty=158.48 (should be ~126.78 for 30%) ← WRONG QTY
- `scaleout-dot-50pct`: qty=264.13 (should be ~211.30 for 50%) ← WRONG QTY

**Sum = 422.61 = FULL POSITION**, not 80%

## Root Cause Analysis
The scale-out order placement logic incorrectly calculated quantities. Unlike the XRP bug (where 30% qty was ~60% of position), this DOT bug shows both orders have inflated quantities that sum to 100% of the position.

Pattern suggests: The 50% and 30% calculations are using wrong denominators or the logic that places them in sequence is malfunctioning.

## Impact
- **Immediate**: If either limit order triggers, the entire DOT position would be sold
- **Scale-out design broken**: No partial exit strategy, only full liquidation
- **Position risk**: User intended to keep 20% for momentum, but entire position at risk

## Fix Required
1. Cancel both DOT scale-out orders
2. Verify position qty: 422.61
3. Place 50% scale-out FIRST: 422.61 * 0.5 = 211.31
4. Place 30% scale-out SECOND: (422.61 - 211.31) * 0.3 / 0.8 ≈ 126.78 OR simply position * 0.3 = 126.78
5. Use timestamp-based client_order_id to prevent duplicate ID errors

## Session Evidence
```
XRP/USD sell limit qty:0.106 lim:1.254 stop:None scaleout-xrp-30pct-1781794517
XRP/USD sell limit qty:0.176 lim:1.197 stop:None scaleout-xrp-50pct-1781794517
DOT/USD sell limit qty:158.48 lim:1.117 stop:None scaleout-dot-30pct
DOT/USD sell limit qty:264.13 lim:1.066 stop:None scaleout-dot-50pct
AAVE/USD sell limit qty:13.6 lim:78.26 stop:None scaleout-aave-50pct-1750184003
AAVE/USD sell limit qty:8.16 lim:81.97 stop:None scaleout-aave-30pct-1750184001
```

## Verification Pattern
Every cycle must validate:
```python
for sym in ['DOT/USD', 'XRP/USD', 'AAVE/USD']:
    # Get position qty
    pos_qty = get_position(sym.replace('/', '')).qty
    # Get open scale-out orders
    scaleout_orders = [o for o in open_orders if 'scaleout' in o.client_order_id and sym in o.symbol]
    total_scaleout = sum(o.qty for o in scaleout_orders)
    expected_total = pos_qty * 0.8  # 50% + 30% = 80%
    
    if abs(total_scaleout - expected_total) > 0.1:
        print(f"BUG DETECTED: {sym} scaleouts sum to {total_scaleout} vs expected {expected_total}")
```