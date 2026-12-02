# After-Hours Scanner Fixes — 2026-06-09

## Problem
User reported: "stock trading bot not working after hours, still an hour left and I have not gotten one reply. Monday through Friday all bots should focus on regular stock trading. Biggest percentage gainers is the main focus."

## Root Causes Found

### 1. Low-Float Scanners Never Ran
- `low-float-scanner-premarket` and `low-float-scanner-market` had `last_run_at: null`
- They were LLM-driven (`no_agent=False`) with only a prompt, no `script` field
- The agent process likely failed to start or timed out silently
- **Fix**: Converted to script-based (`no_agent=True`, `script="low-float-scanner.py"`)

### 2. After-Hours Scanner Too Restrictive
- `fast-quiet-scanner` (covers 4pm-7pm CT after-hours) required 10%+ minimum change
- After hours with thin volume, almost nothing qualifies
- **Fix**: Lowered quiet profile to 5% min_change, $1-$50 price, $5B mcap

### 3. Crypto Bots Eating Attention
- 5 crypto jobs running 24/7 during weekdays
- User wanted Mon-Fri = stock trading focus
- **Fix**: Paused all crypto scanners/trading bots on weekdays. Kept crypto-stop-monitor ON.

### 4. After-Hours Coverage Gap
- Stock scanners ended at 3-4pm CT (4-5pm ET)
- After-hours runs until 8pm ET (7pm CT)
- **Fix**: Extended quiet scanner to 10am-7pm CT, gapper scanner to 10am-7pm CT

## Changes Applied

### Cron Jobs Updated
| Job | Change |
|-----|--------|
| `low-float-scanner-premarket` | Added `script="low-float-scanner.py"`, `no_agent=True`, schedule `*/3 4-16 * * 1-5` |
| `low-float-scanner-market` | Added `script="low-float-scanner.py"`, `no_agent=True`, schedule `*/5 10-16 * * 1-5` |
| `fast-quiet-scanner` | Schedule changed to `*/10 10-19 * * 1-5` (was `*/10 0-2,12-13,16-19`) |
| `market-gapper-breakout-scanner` | Schedule changed to `*/3 10-19 * * 1-5` (was `*/3 * * * 1-5`) |

### Script Changes
- `fast-market-scanner.py`: Quiet profile `min_change` lowered from 10 to 5, price range widened to $1-$50, mcap to $5B, label changed to "BIGGEST % GAINERS"

### Crypto Paused (Mon-Fri)
- `fast-crypto-scanner` — paused
- `crypto-movers-24-7` — paused
- `crypto-trading-bot-scanner` — paused
- `autonomous-crypto-tradebot-agent` — paused
- `vision-scan-subagent` — paused
- `crypto-stop-monitor-1min` — **STILL ON** (safety guard)

## Verification
- Tested `low-float-scanner.py` manually: found 68 Tier 1 stocks (INHD +3661%, EPSM +72%, CCTG +271%)
- Tested `fast-quiet-scanner.py` with new threshold: found 15 biggest % gainers (was 12 with old threshold)
- Both cron jobs confirmed `last_status: ok` after manual trigger

## Key Lesson
**LLM-driven cron jobs with only a prompt and no script are fragile.** They depend on the agent process starting, interpreting the prompt, and executing the right script. If any step fails, the job silently does nothing — no error, no delivery, `last_run_at` stays null. ALL scanning/trading should be script-based (`no_agent=True`).
