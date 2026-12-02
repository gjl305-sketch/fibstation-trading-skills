# Pattern Learning Pipeline — 2026-07-31 16:24 CT Cron Run Confirmation

## Execution Summary
- **Script**: `scripts/pattern_learner.py` ran successfully (exit 0)
- **Input**: `scripts/logs/decision_log.jsonl` (1,268,305 bytes, 4,869 lines)
- **Offset file**: `logs/.pattern_learner_offset` = `{"decision_log": 1268305}`
- **Result**: **No new entries since last run** — offset matches current file size exactly
- **Output**: `logs/learned_patterns.jsonl` unchanged (31 patterns, same as 2026-07-30)
- **Cron job**: `57a3482e18fd` (every 15 min)
- **Run time**: 2026-07-31 16:24 CT (third run of the day)

## Status
**Pipeline healthy but idle** — no new trade decisions logged since 2026-07-30 19:58 UTC. Third consecutive run confirming no new data.

## Anomalies Confirmed (Carried Forward from 2026-07-30)
All critical anomalies documented in `references/2026-07-30-pattern-analysis.md` persist:

| Anomaly | Status |
|---------|--------|
| 100% stop rate (11 stops, 0 targets, 0 scales) | **Unchanged** — contradicts germ-strategy (5% stops, 30% targets, 50% scales) |
| FIEE: 7 stops, 0 wins, -20.06% avg | **Unchanged** — toxic symbol, high confidence (0.85) |
| Duplicate symbols (AMIX/US.AMIX, CYCU/US.CYCU, etc.) | **Unchanged** — symbol normalization missing |
| 13 symbols with 0 exits (772 total enters) | **Unchanged** — pipeline not capturing round-trips |
| Cross-profile gap (hermes-trading decision_log not consumed) | **Unchanged** — hermes-trading profile has 736-byte decision_log at `profiles/hermes-trading/scripts/logs/decision_log.jsonl` (4 scan-only lines) |

## Key State Change Since 2026-07-26 Diagnostic
**The decision_log.jsonl NOW EXISTS** at `scripts/logs/decision_log.jsonl` (1.27 MB, 4,869 lines). The earlier pitfall "Decision Log Is Not Being Written" is **resolved for file existence** — but data quality issues remain:
- 97.7% of entries are `scan`/`enter`/`alert`/`skip`/`reconcile`
- Only 110 exit events total (11 stops, 99 exits)
- No `scale` or `eject` events logged
- Position reconciliation artifacts (STKH: 91 exits vs 15 enters)

## Files Checked
| File | Size | Lines | Status |
|------|------|-------|--------|
| `scripts/logs/decision_log.jsonl` | 1,268,305 bytes | 4,869 | No new lines since 2026-07-30 19:58 UTC |
| `profiles/hermes-trading/scripts/logs/decision_log.jsonl` | 736 bytes | 4 | Exists but scan-only, not consumed |
| `logs/learned_patterns.jsonl` | 7,342 bytes | 31 | Unchanged |
| `logs/.pattern_learner_offset` | 25 bytes | 1 | `{"decision_log": 1268305}` |

## Root Cause Still Active
The trading scripts (`ruthless-momentum-scalper.py`, `moomoo-ruthless-scalper.py`) are **not logging exit/stop/scale/eject events with P&L data**. The decision_log is 97.7% noise — only 110 exit events total.

Until exit logging is fixed in the scalper scripts, the pattern learner will continue to produce:
- False 0% win rates (open positions not closed)
- False 100% win rates (STKH 91 exits all wins — likely reconciliation artifacts)
- No meaningful scale/target hit analysis

## Action Required
1. **Fix exit logging** in `ruthless-momentum-scalper.py` and `moomoo-ruthless-scalper.py` — call `log_decision()` on every position close with `pnl_pct`
2. **Normalize symbols** at ingestion (strip `US.` prefix)
3. **Blacklist FIEE** in scanner filter
4. **Extend pattern learner** to read `profiles/hermes-trading/scripts/logs/decision_log.jsonl`
5. **Add position reconciliation cron** to close orphaned open positions in logs

## Cron Report Template
```json
{
  "run_timestamp": "2026-07-31T16:24:00-05:00",
  "script_exit_code": 0,
  "new_patterns": 0,
  "decision_log_size_bytes": 1268305,
  "decision_log_lines": 4869,
  "offset_before": 1268305,
  "offset_after": 1268305,
  "patterns_total": 31,
  "anomalies_confirmed": 5,
  "status": "IDLE_NO_NEW_DATA"
}
```