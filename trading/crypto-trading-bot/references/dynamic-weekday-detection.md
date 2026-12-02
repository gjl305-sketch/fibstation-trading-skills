# Dynamic Weekday Detection in Trading Scripts

## Problem
Multiple trading scripts had hardcoded "weekend" references that incorrectly triggered on weekdays (e.g., Wednesday), causing misleading voice alerts and log entries.

## Root Cause
Hardcoded strings like:
- `"Market: CLOSED (weekend) -- crypto trades 24/7"`
- `"Weekend volume collapse confirmed"`
- `"weekend lull confirmed"`

These were written assuming low-volume periods = weekends, but crypto has low volume on weekdays too (especially overnight UTC).

## Solution: Dynamic Detection Pattern

```python
from datetime import datetime, timezone

# In any script that needs weekday/weekend awareness:
now = datetime.now(timezone.utc)
is_weekend = now.weekday() >= 5  # 5=Saturday, 6=Sunday
market_status = "CLOSED (weekend)" if is_weekend else "OPEN (weekday)"
volume_note = "Weekend volume is typically lower" if is_weekend else "Weekday session. Volume ratios should be normal."

print(f"Market: {market_status} -- crypto trades 24/7")
print(f"Note: {volume_note}")
```

## Files Fixed (2026-06-17)
| File | Before | After |
|------|--------|-------|
| `scripts/crypto-cycle-scan.py` | Hardcoded weekend | Dynamic `datetime.utcnow().weekday() >= 5` |
| `scripts/vscanner_report.py` | Hardcoded weekend | Dynamic with `weekday/normal activity hours` |
| `profiles/cloudforge/scripts/crypto-cycle-scan.py` | Same | Same fix |
| `profiles/cloudforge/scripts/vscanner_report.py` | Same | Same fix |
| `skills/trading/crypto-trading-bot/SKILL.md` | "Weekend volume collapse" in voice templates | "Low volume confirmed" |

## Voice Alert Templates Updated
- Critical alert example: `"Weekend volume collapse confirmed at zero point one to zero point four x"` → `"Low volume confirmed at zero point one to zero point four x"`
- Session example: `"Weekend volume collapse confirmed"` → `"Low volume confirmed"`

## General Rule for Trading Scripts
**Never assume low volume = weekend.** Crypto markets are 24/7. Low volume occurs:
- Weekend (Sat/Sun UTC)
- Weekday overnight UTC (00:00-12:00 UTC typically)
- Holiday periods
- Summer lulls

Always compute `is_weekend` dynamically and use neutral language ("low volume", "quiet market") unless you specifically mean Saturday/Sunday.

## Verification
```bash
# Test the detection
python3 -c "from datetime import datetime; print('Weekend:', datetime.utcnow().weekday() >= 5)"
# Should print "Weekend: False" on weekdays, "Weekend: True" on Sat/Sun
```