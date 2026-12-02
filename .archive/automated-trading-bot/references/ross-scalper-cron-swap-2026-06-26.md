# Ross Scalper Cron Swap — 2026-06-26 Session

## Change Summary
Switched the primary execution cron (`trading-bot-scanner`, job `37752e7a07c3`) from `stock-gapper-trader.py` to `ross-scalper.py`.

## Before
- Cron: `*/3 6-15 * * 1-5` (every 3 min during market hours 6 AM - 3 PM ET)
- Script: `stock-gapper-trader.py` — loose aggressive-mode parameters, never aligned with documented strategy
- Parameters: MIN_GAP_PCT=1.5, MIN_REL_VOL=1.0, MIN_DOLLAR_VOL=$25K, etc.

## After
- Cron: same schedule (`*/3 6-15 * * 1-5`)
- Script: `ross-scalper.py` — Ross Cameron-style aggressive momentum scalper
- Parameters aligned with strategy:
  - MIN_GAP_PCT = 30.0%
  - MIN_REL_VOL = 5.0x
  - MIN_DOLLAR_VOL = $500K
  - HARD_STOP_PCT = 0.06 (6%)
  - TRAIL_STOP_PCT = 0.03 (3%)
  - MAX_PORTFOLIO_PCT = 0.10 (10%)
  - MAX_LEG_MINUTES = 5
  - Moomoo Level 2 confirmation layer
  - Decision logging (decision_log.jsonl)

## Verification
- Cron job updated: `37752e7a07c3` script now `ross-scalper.py`
- ross-scalper.py ran silently at 5:45 AM ET (correct — no 30%+ gappers with 5x+ vol in early premarket)
- stock-gapper-trader.py parameters also patched to strategy-aligned values (for reference/fallback)
- Parameter audit documented in `references/parameter-alignment-audit-2026-06-26.md` (self-improving-agent skill)

## Why This Matters
The `stock-gapper-trader.py` had severe parameter drift from the documented strategy despite multiple sessions claiming "improvements applied." The running script is the ground truth. `ross-scalper.py` was purpose-built to match the user's aggressive momentum scalping spec and is already aligned.

## Follow-up
- Verify ross-scalper.py end-to-end during live market (Moomoo L2 → Alpaca execution)
- Monitor trade outcomes via `trade-outcome-tracker` cron
- Add catalyst filter + intraday MACD to ross-scalper.py scanner logic