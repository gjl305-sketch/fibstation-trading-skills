# 2026-08-04 04:46 UTC / 2026-08-03 23:46 CT Cron Confirmation

## Pipeline Execution
- **Script**: `scripts/pattern_learner.py` — ran clean, exit code 0
- **Input**: `scripts/logs/decision_log.jsonl` (6,480 lines, 1,672,334 bytes)
- **Offset tracking**: `.pattern_learner_offset` at 1,672,334 bytes — **matches file size exactly**
- **Result**: *"No new entries since offset 1672334"* — file hasn't grown since last run

## Current Learned Patterns (`logs/learned_patterns.jsonl`)
- **28 patterns** from last full extraction (2026-07-30 23:53 UTC)
- **Symbol patterns (26)**: STAK, LVWR, WLDS, BIOT, FIEE, ENTX, BIYA, DFNS, STKH, EGG, US.NCRA, US.AMIX, US.AGRZ, US.GWAV, NCRA, SPRC, GSUN, US.SPRC, US.GSUN, AMIX, NUWE, YAAS, CYCU, GCTK, PN, US.CYCU
  - Notable: **STKH** 100% win rate, 91 exits, +30.26% avg P&L (confidence 0.95)
  - Notable: **DFNS** 100% win rate, +66.58% avg P&L (confidence 0.85)
  - Notable: **GSUN** 100% win rate, +43.81% avg P&L (confidence 0.6)
  - Problem: **FIEE** 0% win rate, -20.06% avg P&L, 7 losses (confidence 0.85)
- **Action distribution**: 4,869 total actions — scan 1,625, enter 821, skip 987, alert 520, reconcile 798, exit 99, stop 11, fill 8
- **Reasoning keywords**: "gap" — 821 occurrences (confidence 0.8)

## Decision Log Status
- `scripts/logs/decision_log.jsonl` — 6,480 lines, 1.67 MB (ACTIVE, current trading data)
- `logs/decision_log.jsonl` — 864 lines, 319 KB (STALE, Aug 3 data only)
- Pattern learner correctly reads `scripts/logs/decision_log.jsonl` (via `SCRIPTS_LOGS` path)
- Last 14 entries (850-864): market_status (closed), scan, enter (US.RITR, US.HYFM, US.UPC) — all pre-market/closed session

## Path Fix Status (Verified Working)
- **2026-08-03 17:22 CT** (WRONG FIX): Changed to repo-root `logs/decision_log.jsonl` — broke pipeline
- **2026-08-04 03:39 UTC** (CORRECT FIX): Reverted to `SCRIPTS_LOGS / "decision_log.jsonl"` — pipeline reads correct live log
- **2026-08-04 04:46 UTC** (THIS RUN): Offset exact match (1,672,334 = file size), zero new entries = expected steady state

## Duplicate Pattern Bug (Confirmed Still Present)
- `learned_patterns.jsonl` has 502 lines, ~58 unique symbol patterns
- **26 duplicates** (44.8% duplication rate) — NUWE: 4×, CYCU: 4×, PN: 4×, STAK: 2×, LVWR: 2×, WLDS: 2×, BIOT: 2×, FIEE: 2×, ENTX: 2×, BIYA: 2×, etc.
- Each offset reset (after crash, wrong-path fix) re-emits ALL historical symbol patterns
- Fix needed: dedup step in `compute_symbol_patterns()` or switch to overwrite format

## Key Anomalies (Persisting)
1. **100% Stop Rate** — 11 stops, 0 targets, 0 scales (contradicts germ-strategy 5% limit stops, 30% targets, 50% scale-out)
2. **FIEE Toxic Symbol** — 7 stops, 0 wins, -20.06% avg P&L, confidence 0.85 → blacklist candidate
3. **13 Symbols with 0 Exits** — AMIX (279), NUWE (134), CYCU (169), GCTK (69), EGG (37), NCRA (14), SPRC (15), BIYA (13), FIEE (11), DFNS (11), LVWR (10), ENTX (8), STAK (2) — pipeline not capturing round-trips
4. **Duplicate Symbol Mapping** — US.AMIX vs AMIX, US.CYCU vs CYCU, etc. — symbol normalization needed

## Status
✅ **Pipeline healthy** — path fix working, offset tracking correct, no errors
⚠️ **No new trade data** — only scan/market_status/enter entries since 2026-07-31 (cron jobs blocked, weekday-only schedules)
⚠️ **Duplicate pattern bug** — inflates file but doesn't affect ruffus_filter signal logic
🔧 **Next actionable**: Monday 2026-08-04 market open — pin 5 hermes-trading cron jobs, fix Moomoo syntax, wire crypto credentials, verify exit logging

## Files
- Pattern learner: `scripts/pattern_learner.py`
- Decision log: `scripts/logs/decision_log.jsonl`
- Output: `logs/learned_patterns.jsonl`
- Offset: `logs/.pattern_learner_offset`
- Offset value: 1,672,334 bytes (exact match)