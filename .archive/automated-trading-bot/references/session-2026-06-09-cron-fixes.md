# Session 2026-06-09 — Cron Job Fixes & Stop-Loss Upgrades

## Cron Jobs Fixed

### 1. crypto-trading-bot-scanner — "cannot schedule new futures"
**Error**: `RuntimeError: cannot schedule new futures after interpreter shutdown`
**Root cause**: Cron runner sends SIGTERM while urllib.request.urlopen is pending
**Fix**: Added SIGTERM handler (`os._exit(0)`) + try/except on main block
**Files changed**: `crypto-trading-bot-scanner.py` (lines 15-20, 266-275)

### 2. daily-heatmap-visual-report — Telegram timeout
**Error**: `Telegram send failed: Timed out`
**Root cause**: LLM-based cron generating visual report via vision-scanner skill — too heavy
**Fix**: Converted to script-based (`daily-heatmap-report.py`), no_agent=true
**New script**: Fetches positions/account from Alpaca REST, formats compact summary

### 3. trading-day-review — "Message too long"
**Error**: `Telegram send failed: Message is too long`
**Root cause**: LLM-based cron generating verbose analysis exceeding 4096 char Telegram limit
**Fix**: Converted to script-based (`trading-day-review.py`), no_agent=true
**New script**: Fetches account/positions/fills, truncates at 3900 chars, warns on missing stops

### 4. fast-crypto-scanner — "Message too long"
**Error**: Intermittent Telegram delivery failure when many coins have MACD signals
**Fix**: Added output truncation: `if len(result) > 3900: result = result[:3900] + "... (truncated)"`

## Stop-Loss Upgrades

### 5. crypto-stop-monitor — Alert-only → Auto-executing
**Before**: Generated text alerts when stop levels hit, no order placement
**After**: Places stop_limit sell orders at -8% when triggered, checks for existing sells first
**Signals**: Hard stop (-8%), warning (-5%), volatility (>12%), profit giveback
**File**: `crypto-stop-monitor.py` — complete rewrite

### 6. stock-gapper-trader — Mandatory stop-loss on creation
**Before**: Only placed stops after -2% loss (too late)
**After**: Every equity position gets -5% stop IMMEDIATELY on first monitor cycle
**Code location**: stock-gapper-trader.py, between EOD check and trailing stops section
**Old code removed**: Redundant "hard stop if missing" section that only triggered at -2%

### 7. small-cap-gappers-6am-8pm — Removed
**Reason**: Redundant hourly scanner overlapping with fast-peak-scanner (every 3 min)
**Job ID**: dd9e9470d2e2

## Position State at Session End
- INHD: 139 shares, EOD market sell queued for tomorrow's open (no stop needed)
- PLUG: 1700 shares, EOD market sell queued for tomorrow's open (no stop needed)
- Crypto: 8 positions, all have scale-out limit sells, stop monitor now auto-executes

## Key Learning: SIGTERM Handling Pattern
```python
import signal, os
def _handle_sigterm(signum, frame):
    os._exit(0)  # os._exit, NOT sys.exit — bypasses interpreter cleanup
signal.signal(signal.SIGTERM, _handle_sigterm)
signal.signal(signal.SIGINT, _handle_sigterm)
```
Apply to ALL Python scripts in no_agent cron jobs. The cron runner's async HTTP client fails during interpreter shutdown if any network call is pending.
