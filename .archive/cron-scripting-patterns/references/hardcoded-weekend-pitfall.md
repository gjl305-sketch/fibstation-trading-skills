# Pitfall: Hardcoded Weekend/Day Assumptions in Cron Scripts

## Problem
Trading and monitoring scripts often contain hardcoded "weekend" references that trigger incorrectly on weekdays, causing misleading alerts and log entries.

## Real Example (2026-06-17)
Multiple scripts said "Weekend volume collapse confirmed" on a **Wednesday**:
- `crypto-cycle-scan.py`: `"Market: CLOSED (weekend) -- crypto trades 24/7"`
- `vscanner_report.py`: `"Market Status: QUIET — weekend/low activity hours"`
- Voice alert templates: `"Weekend volume collapse confirmed at zero point one to zero point four x"`

## Root Cause
Assuming low volume = weekend. But crypto markets are 24/7 and have low volume on weekdays too:
- Weekend (Sat/Sun UTC)
- Weekday overnight UTC (00:00-12:00 UTC typically)
- Holiday periods
- Summer lulls

## Solution: Dynamic Detection

```python
from datetime import datetime, timezone

now = datetime.now(timezone.utc)
is_weekend = now.weekday() >= 5  # 5=Saturday, 6=Sunday

# Use for display/logging
market_status = "CLOSED (weekend)" if is_weekend else "OPEN (weekday)"
volume_context = "weekend/low activity hours" if is_weekend else "weekday/normal activity hours"

print(f"Market: {market_status} -- crypto trades 24/7")
print(f"Market Status: QUIET — {volume_context}")

# Use neutral language for volume unless specifically referring to Sat/Sun
if volume_ratio < 1.5:
    note = "Low volume confirmed"  # NOT "Weekend volume collapse"
```

## Anti-Patterns to Avoid
| ❌ Anti-Pattern | ✅ Correct |
|-----------------|-----------|
| `"Weekend volume collapse"` | `"Low volume confirmed"` |
| `"Weekend lull confirmed"` | `"Quiet market confirmed"` |
| `"Saturday volume is typically lower"` | Dynamic `is_weekend` check |
| Hardcoded day names | `datetime.utcnow().weekday()` |

## Voice Alert Templates
Always use neutral language in voice templates:
```python
# ❌ Wrong
"Weekend volume collapse confirmed at zero point one x"

# ✅ Correct
"Low volume confirmed at zero point one x"

# ✅ Also correct when it IS actually weekend
"Weekend volume confirmed at zero point one x"  # only when is_weekend=True
```

## Cron-Specific Considerations
- Cron jobs run on schedule regardless of day — the script must detect the day at runtime
- Voice alerts persist in Telegram history — incorrect "weekend" on Wednesday erodes trust
- Position monitors running every minute will say "weekend" 7 days/week if hardcoded

## Verification Pattern
```bash
# Test the detection
python3 -c "from datetime import datetime; print('Weekend:', datetime.utcnow().weekday() >= 5)"

# Should print "Weekend: False" on weekdays, "Weekend: True" on Sat/Sun
```

## Files Fixed (Session 2026-06-17)
| File | Fix Applied |
|------|-------------|
| `scripts/crypto-cycle-scan.py` | Dynamic `is_weekend = datetime.utcnow().weekday() >= 5` |
| `scripts/vscanner_report.py` | Dynamic with `weekday/normal activity hours` |
| `profiles/cloudforge/scripts/crypto-cycle-scan.py` | Same fix |
| `profiles/cloudforge/scripts/vscanner_report.py` | Same fix |
| `skills/trading/crypto-trading-bot/SKILL.md` | Voice templates: "Weekend" → "Low volume" |

## General Rule for All Cron Scripts
**Never assume market conditions based on hardcoded day names.** Always compute dynamically:
```python
from datetime import datetime, timezone, timedelta

now_utc = datetime.now(timezone.utc)
now_et = now_utc - timedelta(hours=4)  # or use zoneinfo for DST safety

is_weekend = now_utc.weekday() >= 5
is_premarket = 4 <= now_et.hour < 9 or (now_et.hour == 9 and now_et.minute < 30)
is_market_hours = 9 <= now_et.hour < 16
```