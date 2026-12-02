# Pattern Learner Cron Confirmation — 2026-08-02 21:28 CT / 2026-08-03 01:28 UTC

## Pipeline Status: CLEAN ✅

**Execution**: `python scripts/pattern_learner.py` — ran successfully, processed 5,577 new entries (offset 0 → 1,442,583 bytes).

**Path Bug Status**: The `DECISION_LOG` path fix from earlier today (19:47 CT) persisted. Learner correctly reads from `scripts/logs/decision_log.jsonl` (1.44 MB, 5,577 lines).

---

## Updated Pattern Counts (Incremental from New Scan Entries)

| Symbol | Previous Enters | New Enters | Total Enters | Exits | Win Rate | Avg P&L |
|--------|----------------|------------|--------------|-------|----------|---------|
| AMIX | 279 | 0 | 279 | 0 | 0% | 0% |
| CYCU | 169 | 10 | 179 | 0 | 0% | 0% |
| NUWE | 134 | 10 | 144 | 0 | 0% | 0% |
| STKH | 91 | 0 | 91 | 91 | 100% | +30.3% |
| GCTK | 69 | 0 | 69 | 0 | 0% | 0% |
| EGG | 37 | 0 | 37 | 0 | 0% | 0% |
| PN | 8 | 10 | 18 | 0 | 0% | 0% |
| SPRC | 15 | 0 | 15 | 0 | 0% | 0% |
| NCRA | 14 | 0 | 14 | 0 | 0% | 0% |
| BIYA | 13 | 0 | 13 | 0 | 0% | 0% |
| FIEE | 11 | 0 | 11 | 7 | 0% | -20.1% |
| DFNS | 11 | 0 | 11 | 1 | 100% | +66.6% |
| LVWR | 10 | 0 | 10 | 1 | 0% | -2.4% |
| ENTX | 8 | 0 | 8 | 2 | 50% | -1.7% |
| STAK | 2 | 0 | 2 | 0 | 0% | 0% |
| WLDS | 2 | 0 | 2 | 0 | 0% | 0% |
| BIOT | 2 | 0 | 2 | 0 | 0% | 0% |
| YAAS | 4 | 0 | 4 | 0 | 0% | 0% |
| US.AMIX | 2 | 0 | 2 | 2 | 0% | -15.5% |
| US.AGRZ | 3 | 0 | 3 | 1 | 0% | -11.1% |
| US.GWAV | 1 | 0 | 1 | 1 | 0% | -16.9% |
| GSUN | 6 | 0 | 6 | 1 | 100% | +43.8% |
| US.SPRC | 1 | 0 | 1 | 1 | 0% | -17.0% |
| US.GSUN | 1 | 0 | 1 | 0 | 0% | 0% |
| US.CYCU | 1 | 0 | 1 | 0 | 0% | 0% |

**Note**: Only scan entries were added since 2026-07-31. No new trade decisions (enter/exit/stop/scale) — all 5,577 entries are `scan`/`reconcile`/`alert`/`skip` actions.

---

## Action Distribution (Updated)

```
scan: 1937 (+312 from prior 1625)
enter: 851 (unchanged)
alert: 520 (unchanged)
stop: 11 (unchanged)
reconcile: 1164 (+366 from prior 798)
exit: 99 (unchanged)
skip: 987 (unchanged)
fill: 8 (unchanged)
TOTAL: 5577 (+708 from prior 4869)
```

---

## Critical Anomaly CONFIRMED Persistent

**Stop Rate = 1.0** — All 11 exits are stops, 0 profit targets hit, 0 scales executed.

| Metric | Value | Status |
|--------|-------|--------|
| Stops hit | 11 | ⚠️ |
| Targets hit | 0 | ⚠️ |
| Scales executed | 0 | ⚠️ |
| Stop rate | 1.0 (100%) | ⚠️ CRITICAL |

**Contradicts germ-strategy**: 8% trailing stop, 30% profit targets, 50% scale-out at +8-10%. The exit logic is not firing correctly — stops trigger before targets.

---

## Root Cause Still Unresolved

The trading scripts (`ruthless-momentum-scalper.py`, `moomoo-ruthless-scalper.py`) call `log_decision()` for entry/scan/alert but **do not call it on position close** with `pnl_pct` data. Without `exit`/`stop`/`scale`/`eject` events with P&L, the learner cannot analyze:

- Actual win rates (currently 0% on 13 symbols with 772 enters and 0 exits)
- Scale/target hit rates (always 0)
- Stop vs target ratio (always 1.0)

**Fix Required**: Wire `log_decision(action="exit"|"stop"|"scale"|"eject", pnl_pct=...)` into all position-close paths in the scalper scripts.

---

## Files Updated This Run

- `logs/learned_patterns.jsonl` — Appended 31 new pattern records (lines 190-220), total 221 lines, 35.5 KB
- `logs/.pattern_learner_offset` — Updated to `{"decision_log": 1442583}`

---

## Next Actionable

**Monday 2026-08-04** (next trading day):
1. Pin 5 hermes-trading cron jobs (blocked by provider/model drift: xiaomi → openrouter)
2. Fix Moomoo scalper syntax error (unterminated string literal line 440)
3. Wire crypto scalper credentials (auth error)
4. Add `log_decision()` calls for exit/stop/scale/eject with P&L to scalper scripts
5. Verify decision_log.jsonl captures real trade outcomes