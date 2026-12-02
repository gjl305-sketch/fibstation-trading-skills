# Wolf Momentum Scalper Pattern

**Date:** 2026-07-20
**Session:** Pure momentum scalping system deployment

## Overview

"Wolf" is a pure momentum scalping system that chases raw price action. It tracks the top 10 biggest percentage gainers and only holds stocks in the top 5.

## Rules
1. Track top 10 biggest % gainers at all times
2. Only hold top 5 — sell immediately when falls out
3. Buy instantly when new beast enters top 5
4. Scalp 6-10 range with heavy volume (>3x relative volume)
5. 10% hard stop on every trade
6. Ratchet alerts: +8%, +15%, +23%

## Parameters
```python
TOP_N_SCAN = 20
TOP_N_HOLD = 5
HARD_STOP_PCT = 0.10
RATCHET_LEVELS = [0.08, 0.15, 0.23]
MAX_POSITION_PCT = 0.15
MAX_POSITIONS = 5
SCAN_INTERVAL = 30  # seconds
```

## Scanner Requirements
- TradingView scanner API
- Filter: change > 5%, volume > 100K, close > $1.00, is_primary = true
- Sort by change% descending

## Execution Phases
1. Check hard stops (10% loss → sell)
2. Check top 5 exits (fell out → sell)
3. Check ratchets (+8%, +15%, +23%)
4. Find entry candidates (new top 5, scalp 6-10)
5. Execute orders (limit orders during extended hours)

## Files
- `wolf_scalper.py` — Main scanner + executor
- `wolf_fill_monitor.py` — Real-time fill monitoring
- `wolf_session.py` — Session runner (4AM-8PM ET)
- `wolf_state.json` — Position tracking

## Lessons
1. Extended hours = limit orders only
2. Cancel all orders before placing new ones
3. Always enforce stops (BIYA had none, down 36%)
4. Scanner needs price filter (> $1 to avoid bad data)
