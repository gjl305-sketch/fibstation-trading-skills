---
name: pattern-learner-fix
description: Fix pattern_learner.py reading wrong log file path.
category: trading
---

# Pattern Learner Diagnosis & Fix

## Trigger
Use when running the pattern learner cron job and the results show 0 symbol patterns, 0 stops/targets/scales despite active trading.

## Problem
`scripts/pattern_learner.py` had 4 bugs that caused it to silently produce empty results.

### Bug 1: Wrong file path
`DECISION_LOG` pointed to `LOGS / "decision_log.jsonl"` (root `logs/` dir) which only receives `market_status` heartbeats from `decision_log.py`. Actual trading decisions go to `scripts/logs/decision_log.jsonl` (acct1) and `scripts/logs/decision_log_acct2.jsonl` (acct2).

### Bug 2: Schema mismatch
Log entries use TWO formats:
- Old format: `{"ts": ..., "reasoning": ..., "data": {...}}`
- New format: `{"timestamp": ..., "reason": ..., "details": {...}}`

Only old-format fields were read, silently skipping new-format entries.

### Bug 3: Missing acct2 log
Pattern learner only read acct1 log. Acct2 was never read.

### Bug 4: Wrong exit action name
`compute_stop_analysis()` counted `eject` as targets but real entries use `exit`.

## Fix
1. `DECISION_LOG = SCRIPTS_LOGS / "decision_log.jsonl"` + `DECISION_LOG_ACCT2`
2. `data = e.get("data") or e.get("details", {})`
3. `text = e.get("reasoning") or e.get("reason", "")`
4. `elif action in ("eject", "exit"):`
5. `main()` reads both files, merges, sorts by timestamp

## Verification
After fix: 7877 entries, 40 symbol patterns, 17 stops/99 exits, 0% error rate.