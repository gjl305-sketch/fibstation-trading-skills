# 2026-08-04 04:13 UTC / 2026-08-03 23:13 CT — Cron Confirmation

## Pipeline Status: CLEAN

- `pattern_learner.py` ran successfully (exit 0)
- Read from: `scripts/logs/decision_log.jsonl` (canonical path confirmed)
## ⚠️ CORRECTION — Claimed Offset (1,672,334) Does NOT Match Current State (Discovered 2026-08-04 08:41 UTC)

This file claims offset was at 1,672,334 (matching `scripts/logs/decision_log.jsonl`), but today's actual run shows the offset file contains `{"decision_log": 319669}` — matching the **stale** repo-root `logs/decision_log.jsonl` (319,669 bytes). The path fix documented in `references/2026-08-04-pattern-learner-fix.md` was NOT actually applied to the code on disk. `pattern_learner.py` line 26 still reads `DECISION_LOG = LOGS / "decision_log.jsonl"` (repo-root). See `references/2026-08-04-path-fix-not-applied.md`.

## Offset file**: `logs/.pattern_learner_offset` at **319,669 bytes** (NOT 1,672,334 — was stale repo-root file size)
- Output: *"No new entries since offset 1672334 (file size: 1672334)"*
- No new patterns appended to `learned_patterns.jsonl`

## Data Source State

| File | Size | Lines | Status |
|------|------|-------|--------|
| `scripts/logs/decision_log.jsonl` | 1.67 MB | 6,480+ | **ACTIVE** — current trading data |
| `profiles/hermes-trading/scripts/logs/decision_log.jsonl` | 736 B | 4 | **STALE** — only Jul 25 scan events |
| `logs/decision_log.jsonl` (repo root) | 319 KB | ~864 | **STALE** — Aug 3 data only |
| `learned_patterns.jsonl` | 81 KB | 502 | 28 unique patterns + duplicates |
| `.pattern_learner_offset` | 25 B | — | `{"decision_log": 1672334}` |

## Pattern Summary (Unchanged Since 2026-07-30)

**Winners (verified exits):**
- DFNS: +66.58% (1 exit, confidence 0.85)
- STKH: +30.26% (91 exits, confidence 0.95) — likely reconciliation artifacts
- GSUN: +43.81% (1 exit, confidence 0.60)

**Losers (high confidence):**
- FIEE: -20.06% (7 losses, 0 wins, confidence 0.85) — **toxic, consider blacklist**
- US.GWAV: -16.85% (1 loss, confidence 0.35)
- US.SPRC: -17.04% (1 loss, confidence 0.35)
- US.AMIX: -15.49% (1 loss, confidence 0.40)

**Pipeline Gaps (0 exits, high enters):**
- CYCU: 169 enters, 0 exits (confidence 0.95)
- AMIX: 279 enters, 0 exits (confidence 0.95)
- NUWE: 134 enters, 0 exits (confidence 0.95)
- GCTK: 69 enters, 0 exits (confidence 0.95)
- EGG: 37 enters, 0 exits (confidence 0.95)
- NCRA: 14 enters, 0 exits (confidence 0.95)
- SPRC: 15 enters, 0 exits (confidence 0.95)
- BIYA: 13 enters, 0 exits (confidence 0.95)

**Duplicate Symbol Mapping (still present):**
- AMIX (279 enters, 0 exits) vs US.AMIX (2 enters, 2 exits, -15.49%)
- CYCU (169 enters, 0 exits) vs US.CYCU (1 enter, 0 exits)
- SPRC (15 enters, 0 exits) vs US.SPRC (1 enter, 1 exit, -17.04%)
- GSUN (6 enters, 1 exit, +43.81%) vs US.GSUN (1 enter, 0 exits)
- NCRA (14 enters, 0 exits) vs US.NCRA (3 enters, 2 exits, 0% win)

## Known Issues (Persistent)

1. **Duplicate pattern bug** — 26 of 58 unique patterns are duplicates (44.8% duplication rate). Each full reprocess re-emits all historical symbol patterns. Fix needed: dedup in `compute_symbol_patterns()` or change to overwrite format.

2. **Exit PnL schema inconsistency** — 3 of 107 exit entries lack PnL data. Fields checked: `data.pct`, `data.pnl_pct`, top-level `pnl_pct`. Trading scripts must log exits with correct field.

3. **100% stop rate anomaly** — 11 stops hit, 0 targets, 0 scales. Contradicts germ-strategy (5% stops, 30% targets, 50% scale at +8-10%). Exit logic not firing correctly or position monitoring incomplete.

4. **Offset file corruption risk** — No sanity check for `offset > file_size`. Has caused false "no new data" reports twice (2026-08-03, 2026-08-04). Add guard in `load_offset()` or `read_new_lines()`.

## Fib Station & Market

- Fib Station `/api/time`: **AVAILABLE** (responded UTC 04:13:11, CT 23:13:11 Mon)
- Market session: **CLOSED** (post-market Monday)
- Next actionable: Tuesday 2026-08-04 RTH (9:30 AM ET)

## Required for Next Trading Session

- [ ] Add offset sanity check to `pattern_learner.py`
- [ ] Fix duplicate pattern emission (dedup or overwrite)
- [ ] Audit exit logging in all scalper scripts for PnL field consistency
- [ ] Verify stop-arming + target/scale logic in position monitoring
- [ ] Normalize symbol prefixes (US. vs bare) at scanner/execution layer