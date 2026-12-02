# Quiet Market + Stop Protection Failure Pattern

## When This Pattern Occurs
- No hot signals (score < 50) found during scan
- Market momentum is weak across all scanned pairs
- Existing positions in -2% to -5% range **without stop orders**
- Scale-out limit sells above current market price provide zero downside protection

## Key Distinction
**NOT** a [SILENT] cycle. No hot signals + healthy positions = silent.  
But no hot signals + unprotected positions in warning zone = **WARNING REQUIRED**.

## DOT/USD Case Example (This Session)
- No hot signals: All Alpaca pairs under 3% 1h, none meeting combined score ≥50
- DOT/USD position: -5.43% P&L, entry $1.0153, current $0.908
- Active orders: 2 scale-out limits at $1.117 and $1.066 (both ABOVE market)
- **Stop protection status**: NONE - position fully unprotected
- **Risk**: Will breach -8% hard stop before any scale-out can fill

## Alert Rules for This Pattern
1. **Check orders endpoint** for each position in warning zone
2. If `sell_orders_count == 0` OR all sell orders have limit_price > current_price:
   - Generate voice warning immediately
3. Include in alert:
   - Symbol and % loss
   - Current price vs order prices (showing they are above market)
   - Risk statement (will hit stop before recovery)

## Voice Alert Template
```
Crypto stop alert! [SYMBOL] at [X]% loss, approaching stop. Position unprotected. Scale-out limits above market price provide zero downside protection.
```

## Resolution
Position must either:
1. Cancel scale-out limits, add stop protection, OR
2. Accept risk and monitor closely, OR  
3. Close position via market sell if approaching -8% threshold

## Files Referenced
- `scripts/verify_stop_protection.py` - confirms stop order absence
- `scripts/emergency_sell.py` - handles stop violation execution