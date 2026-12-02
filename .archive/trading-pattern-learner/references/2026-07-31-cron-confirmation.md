# Pattern Learning Pipeline — 2026-07-31 Cron Run Confirmation

## Execution Summary
- **Script**: `scripts/pattern_learner.py` ran successfully (exit 0)
- **Input**: `scripts/logs/decision_log.jsonl` (1,268,305 bytes, 4,869 lines)
- **Offset file**: `logs/.pattern_learner_offset` = `{"decision_log": 1268305}`
- **Result**: **No new entries since last run** — offset matches current file size exactly
- **Output**: `logs/learned_patterns.jsonl` unchanged (31 patterns, same as 2026-07-30)
- **Cron job**: `57a3482e18fd` (every 15 min, 294 completions, last ok 2026-07-30 22:01 CT)
- **Next run**: 2026-07-31 05:25 CT

## Status
**Pipeline is healthy but idle** — no new trade decisions logged since 2026-07-30 19:58 UTC.

## Anomalies Confirmed (Carried Forward from 2026-07-30)
All critical anomalies documented in `references/2026-07-30-pattern-analysis.md` persist:

| Anomaly | Status |
|---------|--------|
| 100% stop rate (11 stops, 0 targets, 0 scales) | **Unchanged** — contradicts germ-strategy (5% stops, 30% targets, 50% scales) |
| FIEE: 7 stops, 0 wins, -20.06% avg | **Unchanged** — toxic symbol, high confidence (0.85) |
| Duplicate symbols (AMIX/US.AMIX, CYCU/US.CYCU, etc.) | **Unchanged** — symbol normalization missing |
| 13 symbols with 0 exits (772 total enters) | **Unchanged** — pipeline not capturing round-trips |
| Cross-profile gap (hermes-trading decision_log not consumed) | **Unchanged** |

## Root Cause Still Active
The trading scripts (`ruthless-momentum-scalper.py`, `moomoo-ruthless-scalper.py`) are **not logging exit/stop/scale/eject events with P&L data**. The decision_log is 97.7% noise (scan/enter/alert/skip/reconcile) — only 110 exit events total.

Until exit logging is fixed in the scalper scripts, the pattern learner will continue to produce:
- False 0% win rates (open positions not closed)
- False 100% win rates (STKH 91 exits all wins — likely reconciliation artifacts)
- No meaningful scale/target hit analysis

## Files Checked
| File | Size | Lines | Status |
|------|------|-------|--------|
| `scripts/logs/decision_log.jsonl` | 1,268,305 bytes | 4,869 | No new lines since 2026-07-30 19:58 UTC |
| `logs/learned_patterns.jsonl` | 7,342 bytes | 31 | Unchanged |
| `logs/.pattern_learner_offset` | 25 bytes | 1 | `{"decision_log": 1268305}` |
| `logs/trading_events.jsonl` | Not found in scripts/logs/ | — | Not being read (path mismatch) |

## Action Required
1. **Fix exit logging** in `ruthless-momentum-scalper.py` and `moomoo-ruthless-scalper.py` — call `log_decision()` on every position close with `pnl_pct`
2. **Normalize symbols** at ingestion (strip `US.` prefix)
3. **Blacklist FIEE** in scanner filter
4. **Extend pattern learner** to read `profiles/hermes-trading/scripts/logs/decision_log.jsonl`
5. **Add position reconciliation cron** to close orphaned open positions in logs

## Cron Report Template (for future runs)
```json
{
  "run_timestamp": "2026-07-31T05:10:00-05:00",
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

---

## 2026-07-31 08:55 CT — Second Cron Run Confirmation

**Execution Summary:**
- **Script**: `scripts/pattern_learner.py` ran successfully (exit 0)
- **Input**: `scripts/logs/decision_log.jsonl` (1,268,305 bytes, 4,869 lines)
- **Offset file**: `logs/.pattern_learner_offset` = `{"decision_log": 1268305}`
- **Result**: **No new entries since last run** — offset matches current file size exactly
- **Output**: `logs/learned_patterns.jsonl` unchanged (31 patterns, same as 2026-07-30)
- **Cron job**: `57a3482e18fd` (every 15 min)
- **Next run**: 2026-07-31 09:10 CT

**Status**: **Pipeline healthy but idle** — no new trade decisions logged since 2026-07-30 19:58 UTC. Second consecutive run confirming no new data.

**Anomalies Confirmed (Carried Forward):**
All 5 critical anomalies from 2026-07-30 persist unchanged.

**Files Checked:**
| File | Size | Lines | Status |
|------|------|-------|--------|
| `scripts/logs/decision_log.jsonl` | 1,268,305 bytes | 4,869 | No new lines since 2026-07-30 19:58 UTC |
| `logs/learned_patterns.jsonl` | 7,342 bytes | 31 | Unchanged |
| `logs/.pattern_learner_offset` | 25 bytes | 1 | `{"decision_log": 1268305}` |

**Cron Report:**
```json
{
  "run_timestamp": "2026-07-31T08:55:00-05:00",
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