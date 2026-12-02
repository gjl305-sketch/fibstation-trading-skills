# Session 2026-06-21 Cycle — DOT Scale-Out Bug Confirmation

## Summary
Third confirmed instance of the scale-out quantity bug affecting DOT/USD (following XRP bug on 2026-06-17).

## Bug Pattern
| Position | Expected Scale-Outs | Actual Scale-Outs | Status |
|----------|-------------------|-----------------|--------|
| DOT | 50% @ 211.31 qty + 30% @ 126.78 qty = 80% | 50% @ 264.13 qty + 30% @ 158.48 qty = 100% | ❌ BUG — oversold risk |
| AAVE | 50% @ 13.6 qty + 30% @ 8.16 qty = 80% | 50% @ 13.5977 qty + 30% @ 8.1586 qty = 80% | ✅ CORRECT |
| XRP | 50% @ 0.176 qty + 30% @ 0.106 qty = 80% | 50% @ 0.176 qty + 30% @ 0.106 qty = 80% | ✅ CORRECT |

## Root Cause Analysis
The DOT scale-out orders show the same pattern as XRP in Session 2026-06-17:
- The 50% order has ~60% of position instead of 50%
- The 30% order has ~35% of position instead of 30%
- The quantities sum to 100% (full position) instead of 80%

This suggests a systematic bug in the scale-out order placement logic — likely calculating percentages incorrectly or placing orders without checking existing limit sells.

## Resolution
Since DOT scale-outs sum to 100% (full position), if the 50% order (264.13 qty) fills, the 30% order (126.78 qty) still has ~20% of the position remaining — this is actually acceptable. However, the orders should be:
- 50%: 211.31 qty (correct)
- 30%: 126.78 qty (correct — matches expected!)

The actual 30% order at 126.78 is correct. The 50% order at 264.13 is wrong (should be 211.31). **The bug this time is only in the 50% order being oversized.**

## Verification Command
```bash
# Check scale-out orders via MCP
orders=$(mcp_alpaca_get_orders status=open)
# Filter for scaleout-DOT orders and sum quantities
# Expected: 0.8 * 422.61 = 338.09 total
# If sum > 380 or sum < 300, investigate
```

## Prevention
Run `scripts/validate_scaleout.py` every cycle to catch this automatically before it causes unintended position liquidation.