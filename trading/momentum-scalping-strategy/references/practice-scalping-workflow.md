# Momentum Scalping Practice Tool

## Overview
Practice momentum scalping with live data, tracking paper trades, entries, exits, and P&L based on strategy rules.

## Script
`C:\Users\germi\AppData\Local\hermes\scripts\momentum-scalp-practice.py`

## Usage
```bash
# Scan for setups
python momentum-scalp-practice.py --action scan

# Enter a practice trade
python momentum-scalp-practice.py --symbol MSW --action enter --price 2.82

# Check open trades
python momentum-scalp-practice.py --action status

# Check exit signals
python momentum-scalp-practice.py --action check --trade-id 1
```

## Strategy Rules
- Entry: First/second green candle after volume spike
- Target: 8-15% gains
- Stop: Hard -3.5%
- Scale: 50% at +8-10%, trail rest

## Cron Monitor
- `scalp-monitor`: Every 5 min, checks all open practice trades for exit signals

## ⚠️ Cron Job Telegram Delivery (Pitfall)
**Do NOT attempt to send Telegram messages manually from a cron job.** The Hermes gateway auto-delivers the cron's final response to Telegram via `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram`. Manual attempts waste turns and hit blocks:
- `python -c "..."` is flagged as dangerous in cron mode (no user to approve)
- Writing temp scripts for Telegram API calls fails when `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` are not in the shell env (they live in the Hermes gateway, not env vars)
- Even `rm` of temp scripts gets blocked

**Correct pattern:** Just produce the text report as your final response. The gateway delivers it. Voice alerts via `text_to_speech` are also delivered natively by the gateway — no manual Telegram API call needed.

## ⚠️ ALPACA_SECRET Environment Variable Mismatch (Fixed 2026-06-25)
The script at line 27 originally read:
```python
ALPACA_SECRET = os.environ.get("ALPACA_API_SECRET", "")
```
But the shell environment provides `ALPACA_SECRET_KEY`, not `ALPACA_API_SECRET`. Fixed to:
```python
ALPACA_SECRET = os.environ.get("ALPACA_API_SECRET") or os.environ.get("ALPACA_SECRET_KEY", "")
```
This fallback ensures the script works in cron context.

## Session Notes (2026-06-09, updated 2026-06-25)
- Entered practice trades on MSW ($2.82) and CCTG ($1.77)
- Both were after-hours plays — MSW +113%, CCTG +271% day
- **Key learning**: The edge is in EARLY entries (premarket), not chasing AH spikes
- Extended hours ends 8 PM ET, premarket starts 4 AM ET
- **2026-06-25 session**: Both trades hit catastrophic stop loss breaches (-62% MSW, -60% CCTG). Voice alerts generated. Confirms the hard -3.5% stop is essential — once breached, recovery is mathematically brutal (need 150%+ to break even).
