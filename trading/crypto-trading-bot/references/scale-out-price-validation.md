# Scale-Out Price Validation Lesson

## Issue Discovered
During routine position monitoring (2026-06-22), XRP scale-out orders were found with inverted pricing:
- 30% scale-out order at $1.254 (higher price)
- 50% scale-out order at $1.197 (lower price)

This violates the standard scale-out strategy where 50% exits at lower price, 30% at higher.

## Correct Scale-Out Order Sequence

| Tier | Quantity | Price Target | Condition |
|------|----------|--------------|-----------|
| 50% | 0.5 × position | +5% from entry | First to place |
| 30% | 0.3 × position | +10% from entry | Higher than 50% tier |
| 20% | 0.2 × position | Trail remaining | Last tier |

## Verification Pattern

After any scale-out placement, verify with:
```bash
# Check open orders for crypto scale-outs
python3 -c "
import json
# Filter orders where symbol contains '/USD' and side='sell'
# Verify limit_price ascending for 50% then 30% tiers
"
```

## Key Learning
The 50% scale-out at lower price fills FIRST. If prices are inverted, the higher-price order (30% tier) never fills because price didn't reach that level after the 50% exited.

---
*Documented from session 2026-06-22 autonomous monitoring cycle*