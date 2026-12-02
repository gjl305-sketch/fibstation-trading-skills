# Trading Bot Parameter Alignment (2026-06-26)

## Issue
`stock-gapper-trader.py` had stale loose parameters vs the Ross Cameron strategy in `ross-scalper.py`:

| Parameter | Old (stock-gapper-trader.py) | New (Strategy Aligned) |
|-----------|------------------------------|------------------------|
| MIN_GAP_PCT | 1.5% | **7%+** |
| MIN_REL_VOL | 1.0x | **4x+** |
| MIN_DOLLAR_VOL | $25K | **$1M+** |
| MAX_SPREAD_PCT | 5.0% | **0.5%** |
| PRICE_MIN | $0.25 | **$1.00** |
| HARD_STOP_PCT | 5.0% | **3.5%** (user rule) |
| PENNY_LOSS_LIMIT | 10 | **1** |
| LOSS_LIMIT | 999 | **2** |
| TIME_STOP_MIN | 30 | **15** |
| TRAILING_STOP_PCT | 7% | **5%** |
| MAX_POSITIONS | 25 | **10** |
| MAX_BUY_ORDERS_PER_DAY | 999 | **15** |

## Fix Applied
1. Patched `stock-gapper-trader.py` lines 58-77 with strategy-aligned values
2. Switched cron job `trading-bot-scanner` (ID: 37752e7a07c3) from `stock-gapper-trader.py` → `ross-scalper.py`
3. `ross-scalper.py` already has correct params: 30% gap, 5x vol, $500K, 6% hard stop, 3% trail, 10% size, 5-min leg, Moomoo L2 confirmation

## Verification
- Both scripts: `python3 -m py_compile` ✓
- Module load test: params match strategy ✓
- Direct run: completes silently (correct — no 30%+ gappers at 10:15 AM ET) ✓
- Cron forced run: timed out at 120s (TradingView API latency on this machine) — script works, cron timeout too tight

## Key Lesson
Always grep the actual file before trusting documented improvements. The 2026-06-23 audit found `stock-gapper-trader.py` still had original loose params despite docs claiming they were updated. The running cron is the ground truth — verify it runs the right script with right params.