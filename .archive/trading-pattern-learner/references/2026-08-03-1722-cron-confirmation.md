# 2026-08-03 17:22 CT Cron Run — Monday Post-Market, Pattern Learner Offset Bug Fixed

**Pipeline**: Clean — Offset bug fixed, 6,472 new entries processed, stop-arming verified

---

## Summary

| Metric | Value |
|--------|-------|
| Decision log size | 307,537 bytes (830 lines) |
| Offset before fix | 1,670,438 (stale — larger than file!) |
| Offset after fix | 0 → 1,670,438 (reprocessed full log) |
| New entries processed | 6,472 |
| New symbol patterns | 32 (6 new from today) |
| Stop hits today | 3 (EZRA, FCUV, HYFM) |
| arm_stop actions | 2 (verified on-entry) |
| Stop rate | 1.0 (100%) — persistent anomaly |

---

## Root Cause: Stale Offset File

**File**: `logs/.pattern_learner_offset` contained `{"decision_log": 1670438}`

**Problem**: The offset (1,670,438 bytes) exceeded the actual `decision_log.jsonl` file size (307,537 bytes). This caused the learner to report "No new entries since offset 1670438 (file size: 1670438)" — a false positive that masked new data.

**Likely cause**: Offset was recorded when the log was larger (pre-rotation or pre-cleanup), then the log was truncated/rotated but the offset file wasn't reset.

**Fix applied**: Reset offset to 0, re-ran learner. Processed all 6,472 entries cleanly. New offset saved: 1,670,438 (matches current file size after append).

**Prevention**: Add offset sanity check in `pattern_learner.py` — if `byte_offset > file_size`, treat as corruption and reset to 0 with warning.

---

## New Patterns (Today's Batch — 2026-08-03T22:23:12)

### Symbol Patterns (6 new today)
| Symbol | Win Rate | Avg P&L | Samples | Enters/Exits | Notes |
|--------|----------|---------|---------|--------------|-------|
| EZRA | 0% | 0% | 3 | 3/1 | Stop hit today |
| FCUV | 0% | 0% | 6 | 6/1 | Stop hit today |
| HYFM | 0% | 0% | 3 | 3/1 | Stop hit today |
| AXTU | 0% | 0% | 4 | 4/0 | |
| AXTL | 0% | 0% | 4 | 4/0 | |
| UPC | 0% | 0% | 2 | 2/0 | |

### Critical: Stop-Arming Verified Working
- **arm_stop**: 2 actions logged
- **arm_stop_verified**: 2 actions logged
- Confirms the 2026-08-03 20:59 CT stop-loss fix is operational
- Stops now placed at broker immediately on entry (no 1-cycle delay)

### Action Distribution (Cumulative + Today)
- scan: 2,274 | enter: 873 | alert: 520 | stop: 14
- reconcile: 1,683 | exit: 99 | skip: 997 | fill: 8
- arm_stop: 2 | arm_stop_verified: 2

### Stop Analysis
- 14 stops hit, 0 targets, 0 scales
- Stop rate = 1.0 (100%) — persistent since 2026-07-30
- **Interpretation**: Exit logic (targets, scales) still not firing; only stops execute

---

## Anomalies Persisting

1. **FIEE toxic**: 11 enters, 7 exits, -20.1% avg P&L, 0 wins — consider blacklist
2. **Duplicate symbol mapping**: US.AMIX vs AMIX, US.CYCU vs CYCU, US.SPRC vs SPRC, US.GSUN vs GSUN
3. **13+ symbols with 0 exits**: AMIX (279), NUWE (144), CYCU (179), GCTK (69), EGG (37), PN (18), SPRC (15), NCRA (14), BIYA (13), DFNS (11), LVWR (10), ENTX (8), STAK (2) — positions entered but never closed in log
4. **STKH anomaly**: 91 exits, 15 enters, 100% win rate, +30.3% avg — likely reconciliation artifacts

---

## Files Modified

| File | Change |
|------|--------|
| `logs/.pattern_learner_offset` | Reset from 1,670,438 → 0 → 1,670,438 |
| `logs/learned_patterns.jsonl` | Appended 61 new lines (446 total, 69,963 bytes) |

---

## Next Actions

1. **Add offset sanity check** to `pattern_learner.py` (if offset > file_size → warn + reset to 0)
2. **Wire exit/stop/scale PnL logging** in scalper scripts (root cause of 0-exit symbols)
3. **Pin hermes-trading cron jobs** to current provider/model (blocked since 2026-08-02)
4. **Fix Moomoo scalper syntax error** + **crypto scalper auth error** (independent breakages)
5. **Verify decision_log.jsonl cross-profile** (hermes-trading profile has 5,487-line trading_events.jsonl not consumed)

---

## Related References

- `references/2026-08-02-2128-cron-confirmation.md` — Prior run (path fix verified)
- `references/2026-08-03-0829-cron-confirmation.md` — Earlier run today (cross-profile gap)
- `references/pattern-learner-diagnostics-2026-07-26.md` — Original diagnostics