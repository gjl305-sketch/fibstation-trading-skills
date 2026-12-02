# Practice Trading Workflow

## Overview
Practice momentum scalping with live data using `momentum-scalp-practice.py`.

## Files
- Script: `C:\Users\germi\AppData\Local\hermes\scripts\momentum-scalp-practice.py`
- Data: `C:\Users\germi\AppData\Local\hermes\scripts\scalp_practice.json`
- Cron: `scalp-monitor` (every 5 min)

## Workflow

### 1. Scan for Setups
```bash
python momentum-scalp-practice.py --action scan
```
Shows current extended hours movers with prices.

### 2. Enter Practice Trade
```bash
python momentum-scalp-practice.py --symbol MSW --action enter --price 2.82
```
Creates trade with:
- Entry price
- Stop loss (-3.5%)
- Targets (+8%, +10%, +15%)
- Position size ($5K)

### 3. Monitor Trades
```bash
python momentum-scalp-practice.py --action status
```
Shows all open trades with current P&L.

### 4. Check Exit Signals
```bash
python momentum-scalp-practice.py --action check --trade-id 1
```
Checks if stop loss or targets hit.

## Strategy Rules
- Entry: First/second green candle after volume spike
- Stop: Hard -3.5% (NEVER widen)
- Target 1: +8% (sell 50%)
- Target 2: +10% (trail stop)
- Target 3: +15% (exit remainder)
- No overnight holds
- No chasing

## Learning Objectives
1. **Entry timing** — catch the move early, not after it's happened
2. **Stop discipline** — respect the -3.5% stop
3. **Scale-out execution** — sell 50% at +8%, trail the rest
4. **Pattern recognition** — what setups work best
5. **Risk management** — preserve capital, cut losers fast

## Key Lessons from Session
- Extended hours (4-8 PM) has explosive moves but often fading
- Premarket (4-9:30 AM) is where real scalps are
- Don't chase stocks that already moved 100%+
- Focus on early entries, not late chases
- **2026-06-25**: Both paper trades (MSW, CCTG) hit catastrophic stop loss breaches (-62%, -60%) demonstrating why the hard -3.5% stop is non-negotiable. Once breached, recovery requires 150%+ gains to break even.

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
