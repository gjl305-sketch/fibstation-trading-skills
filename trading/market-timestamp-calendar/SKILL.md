---
name: market-timestamp-calendar
description: Market-aware timestamp, calendar, and trading session detection. Provides current market time, session detection, market holidays, and trading calendar for all 4 agents.
version: 1.0.0
author: Hermes
tags: [trading, calendar, timestamp, session, market-hours]
---

# Market Timestamp & Calendar Skill

## Purpose
Provides every Hermes trading agent with accurate time, session detection, and market calendar awareness. Every agent's bootstrap loads this skill first to orient itself in time.

## Core Functions

### Market Session Detection
Uses Alpaca MCP `get_clock()` to determine:
- Is market open?
- Which session: pre-market, regular, after-hours, or closed
- Time until next session open/close
- Next market holiday

### Session Schedule (ET)
| Session | Time (ET) | Days | Notes |
|---------|-----------|------|-------|
| Pre-market | 4:00 AM - 9:30 AM | Mon-Fri | Full trading, all scanners active |
| Regular | 9:30 AM - 4:00 PM | Mon-Fri | Primary momentum window |
| Extended/After-hours | 4:00 PM - 8:00 PM | Mon-Fri | Active trading continues |
| Crypto | 24/7 | All days | Weekend full sizing |

### Market Holidays
Fetches from Alpaca calendar or web. Common 2026 US market holidays:
- New Year's Day: Jan 1
- MLK Day: Jan 19
- Presidents' Day: Feb 16
- Good Friday: Apr 3
- Memorial Day: May 25
- Juneteenth: Jun 19
- Independence Day: Jul 4 (observed Jul 3)
- Labor Day: Sep 7
- Thanksgiving: Nov 26
- Christmas: Dec 25

#### Time Resolution — ALWAYS use Python, not `TZ=` env override
MSYS/bash on Windows returns **wrong** times when `TZ=America/New_York date`
or `TZ=America/Chicago date` are used (observed 2026-08-04: TZ override gave
21:08 local when real time was 16:08 CT). **Never trust `TZ=` date overrides.**

Use Python for authoritative time:
```python
python -c "from datetime import datetime,timezone,timedelta; u=datetime.now(timezone.utc); print('ET',(u-timedelta(hours=4)).strftime('%a %Y-%m-%d %H:%M')); print('CT',(u-timedelta(hours=5)).strftime('%a %Y-%m-%d %H:%M'))"
```
- Always compute both ET and CT this way before stating a time or date.
- Never assume the day of week from context; compute it.
- Session is ET-based. Currently ET is UTC-4 (EDT), CT is UTC-5 (CDT).

## Agent Time Awareness
Every agent on boot:
1. Calls Alpaca `get_clock()` → determines if open/closed/session
2. Checks current time in ET and CT
3. Determines what scanners/trading modes should be active
4. Reports: "Pre-market session active. Gap scanners running every 3 min."

### Quick Reference
```python
# Get clock status via Alpaca MCP
clock = mcp_alpaca_get_clock()
# Returns: is_open, next_open, next_close, timestamp

# Session detection logic
def get_session(hour_et, minute_et):
    if hour_et < 4 or hour_et >= 20:
        return "closed"
    elif hour_et < 9 or (hour_et == 9 and minute_et < 30):
        return "pre-market"
    elif hour_et < 16:
        return "regular"
    else:
        return "after-hours"
```

## Agent Bootstrap Integration
Every agent's prefill_boot.md loads this skill and runs session detection as step 0:
```
[AGENT_NAME] timestamp: [TIME] ET / [TIME] CT
Session: [PRE-MARKET | REGULAR | AFTER-HOURS | CLOSED]
Market: [OPEN | CLOSED — next open/close at TIME]
Next holiday: [DATE — HOLIDAY NAME]
```

## Cron Scheduling Reference
| Schedule Pattern | Meaning |
|-----------------|---------|
| `*/3 6-15 * * 1-5` | Every 3 min, 6AM-3PM ET (4AM-1PM ET premarket), Mon-Fri |
| `*/5 4-14 * * 1-5` | Every 5 min, 4AM-2PM ET, Mon-Fri |
| `0 20 * * 0` | 8PM ET Sunday (Sunday gap scan) |
| `*/15 * * * 0,6` | Every 15 min Sat-Sun (crypto weekend) |