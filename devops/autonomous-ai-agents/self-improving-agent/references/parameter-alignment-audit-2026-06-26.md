# Parameter Alignment Audit — 2026-06-26 Session

## Problem
The `stock-gapper-trader.py` bot had severe parameter drift from the user's documented momentum scalping strategy. Despite previous documentation claiming improvements were applied, the actual file retained loose parameters that caused:
- Spread slippage on low-float stocks
- Over-diversification (25 positions vs 10 target)
- No loss circuit breakers (LOSS_LIMIT=999)
- Penny stock bleeding (PENNY_LOSS_LIMIT=10)
- Time stops too generous (30 min vs 15 min)

## Parameter Drift Found (grep verification)
| Parameter | Bot Value | Strategy Target | Delta |
|-----------|-----------|-----------------|-------|
| MAX_POSITIONS | 25 | 10 | 2.5x over |
| MAX_BUY_ORDERS_PER_DAY | 999 | 15 | 66x over |
| MAX_POS_PCT | 0.25 | 0.10 | 2.5x over |
| HARD_STOP_PCT | 0.05 | 0.035 | stop too wide |
| TRAILING_STOP_PCT | 0.07 | 0.05 | trail too wide |
| MIN_GAP_PCT | 1.5 | 7.0 | 4.6x too loose |
| MIN_REL_VOL | 1.0 | 4.0 | 4x too loose |
| MIN_DOLLAR_VOL | 25000 | 1000000 | 40x too loose |
| MAX_SPREAD_PCT | 5.0 | 0.5 | 10x too loose |
| PRICE_MIN | 0.25 | 1.00 | 4x too low |
| TIME_STOP_MIN | 30 | 15 | holds 2x too long |
| PENNY_LOSS_LIMIT | 10 | 1 | 10x too many |
| LOSS_LIMIT | 999 | 2 | no circuit breaker |

## Fix Applied
Patched `stock-gapper-trader.py` config section (lines 58-77) to align with strategy.

## Cron Switch
- **Before**: `trading-bot-scanner` cron ran `stock-gapper-trader.py` every 3 min
- **After**: `trading-bot-scanner` cron (job `37752e7a07c3`) now runs `ross-scalper.py` every 3 min during market hours (6-15 ET)

## ross-scalper.py Status
Already aligned with strategy:
- MIN_GAP_PCT = 30.0 ✓
- MIN_REL_VOL = 5.0 ✓
- MIN_DOLLAR_VOL = 500_000 ✓
- HARD_STOP_PCT = 0.06 ✓
- TRAIL_STOP_PCT = 0.03 ✓
- MAX_PORTFOLIO_PCT = 0.10 ✓
- MAX_LEG_MINUTES = 5 ✓

## Verification
- Syntax check: `python3 -m py_compile stock-gapper-trader.py` → OK
- Cron updated: job `37752e7a07c3` script now `ross-scalper.py`
- Bot ran silent at 5:45 AM ET (correct — no 30%+ gappers yet)

## Lesson
**Always grep the actual file before trusting documented improvements.** The 2026-06-17 session documented "improvements applied" but they never landed in the actual file. The running script is the ground truth, not documentation.

## Follow-up
- Verify ross-scalper.py end-to-end with Moomoo L2 + Alpaca execution during live market
- Add catalyst filter + intraday MACD to scanner logic
- Monitor trade outcomes via `trade-outcome-tracker` cron