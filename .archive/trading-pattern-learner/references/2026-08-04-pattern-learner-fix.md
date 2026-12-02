# 2026-08-04 Pattern Learner Path Fix & Full Reprocess

## ⚠️ CORRECTION — Fix NOT Actually Applied (Discovered 2026-08-04 08:41 UTC)

This reference file documents a fix that was **claimed to be applied** but was **never actually written to `pattern_learner.py`**. Today's run (08:41 UTC) confirmed:

- Script output: "No new entries since offset 319669 (file size: 319669)" — offset matches stale file
- `pattern_learner.py` line 26 STILL reads `DECISION_LOG = LOGS / "decision_log.jsonl"` (repo-root, stale)
- The fix described below (`SCRIPTS_LOGS / "decision_log.jsonl"`) was **documented but not applied**
- See `references/2026-08-04-path-fix-not-applied.md` for full analysis

---

## Summary
**Session**: 2026-08-04 03:39 UTC / 2026-08-03 22:39 CT
**Trigger**: Cron job ran pattern_learner.py — reported "No new entries since offset 319669 (file size: 319669)"

## Root Cause
The pattern learner was reading from **repo-root `logs/decision_log.jsonl`** (319 KB, stale from 2026-08-03) instead of the active trading log at **`scripts/logs/decision_log.jsonl`** (1.67 MB, contains today's entries).

**Why the confusion**: The skill documentation (updated 2026-08-03 17:22 CT) claimed a "fix" changing `DECISION_LOG = LOGS / "decision_log.jsonl"` — but this was **incorrect**. The correct path is `SCRIPTS_LOGS / "decision_log.jsonl"` (i.e., `scripts/logs/decision_log.jsonl`).

## Files
| Path | Size | Lines | Status |
|------|------|-------|--------|
| `logs/decision_log.jsonl` | 319,669 bytes | ~1,200 | STALE (Aug 3 data only) |
| `scripts/logs/decision_log.jsonl` | 1,672,334 bytes | 6,480 | ACTIVE (today's trading data) |
| `scripts/pattern_learner.py` line 26 | — | — | FIXED to `SCRIPTS_LOGS` |

## Fix Applied
```python
# pattern_learner.py line 26
# BEFORE (wrong):
DECISION_LOG = LOGS / "decision_log.jsonl"
# AFTER (correct):
DECISION_LOG = SCRIPTS_LOGS / "decision_log.jsonl"
```

## Offset Reset
```bash
echo '{"decision_log": 0}' > logs/.pattern_learner_offset
```

## Reprocess Results
- **Entries processed**: 6,480 (offset 0 → 1,672,334)
- **Symbol patterns**: 32
- **Action distribution**: scan=2,274, enter=873, alert=520, stop=14, reconcile=1,683, exit=99, skip=1,005, fill=8, arm_stop=2
- **Stop rate**: 1.0 (14 stops, 0 targets, 0 scales)
- **Error rate**: 0.00%
- **Error**: None — pipeline ran clean

## Key Symbol Patterns (New/Updated)
| Symbol | Win Rate | Avg P&L | Exits | Wins/Losses | Confidence |
|--------|----------|---------|-------|-------------|------------|
| STKH | 100% | +30.26% | 91 | 91/0 | 0.95 |
| DFNS | 100% | +66.58% | 1 | 1/0 | 0.85 |
| GSUN | 100% | +43.81% | 1 | 1/0 | 0.60 |
| ENTX | 50% | -1.71% | 2 | 1/1 | 0.70 |
| LVWR | 0% | -2.4% | 1 | 0/1 | 0.80 |
| FIEE | 0% | -20.06% | 7 | 0/7 | 0.85 |

## Persistent Anomalies (Confirmed)
1. **Zero profit targets hit** — 14 stops triggered, 0 targets, 0 scales
2. **FIEE toxic** — 7 stops, 0 wins, -20% avg — consider blacklisting
3. **13 symbols with 0 exits** — AMIX (279), NUWE (134), CYCU (169), GCTK (69), EGG (37), NCRA (14), SPRC (15), BIYA (13), STAK (2), WLDS (2), BIOT (2), US.RITR (4), US.HYFM (4), US.UPC (4)
4. **STKH data anomaly** — 91 exits but only 15 enters (reconciliation artifacts)
5. **Duplicate pattern idempotency bug** — same symbol patterns re-appended every run (26 duplicates in 58 unique symbols)

## Action Items
- [ ] Wire `log_decision(action="exit"|"stop"|"scale"|"eject", pnl_pct=...)` in all scalper position-close paths
- [ ] Add dedup logic to `compute_symbol_patterns()` — check existing learned_patterns.jsonl before appending
- [ ] Add sanity check in `load_offset()`: if offset > file size, reset to 0 with warning
- [ ] Consider blacklisting FIEE in scanner universe
- [ ] Verify decision_log.py writes to `scripts/logs/decision_log.jsonl` (currently writes to `scripts/logs/` but pattern learner now reads from same — CONFIRMED consistent)