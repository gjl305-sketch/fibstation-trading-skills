# Pattern Learner Cron Run — 2026-08-03 08:29 CT (UTC 08:29:20)

## Run Summary
- **Timestamp**: 2026-08-03 08:29:20 UTC / 03:29:20 CT
- **Exit code**: 0 (clean)
- **New entries processed**: 8 (all `_scan` cycle-start events)
- **Error rate**: 0.00% (0/8)
- **Offset**: 1,443,978 → 1,445,522 (byte)

## Data Sources
| Source | Path | Lines | Status |
|--------|------|-------|--------|
| decision_log.jsonl | `scripts/logs/decision_log.jsonl` | 5,592 | ✅ Readable, scan-only since 2026-07-31 |
| learned_patterns.jsonl | `logs/learned_patterns.jsonl` | 228 | ✅ 58 unique patterns + 170 duplicates/metadata |
| offset file | `logs/.pattern_learner_offset` | — | ✅ `{"decision_log": 1445522}` |

## Decision Log Action Distribution (lifetime)
- scan: 1951, reconcile: 1164, skip: 988, alert: 520, enter: 851, fill: 8, exit: 99, stop: 11
- 96 unique trade symbols

## Key Findings

### 1. Duplicate Symbol Patterns (BUG — new discovery)
26 of 58 symbol_pattern entries in `learned_patterns.jsonl` are duplicates. The skill claims idempotency ("Stores only new unseen patterns") but this is false — aggregate patterns are re-appended on each run without dedup.

**Worst offenders**: NUWE 4×, CYCU 4×, PN 4×, plus 23 more at 2× each.

**Root cause**: `compute_symbol_patterns()` recomputes over ALL entries in the current batch but the patterns are aggregate stats over ALL historical data for that symbol. If the offset resets, the same patterns re-emit.

### 2. PnL Data Schema Gap (new detail)
107 exit entries in decision_log.jsonl, but 3 lack PnL data. This causes 0% avgPnL on high-volume symbols (AMIX: 279 enters, 0 exits with PnL). The learner checks `data.pct`, `data.pnl_pct`, top-level `pnl_pct` but may miss `details.pnl_pct` or `data.pnl`.

### 3. Only STKH Is Consistently Profitable (historically confirmed)
| Symbol | Win Rate | Avg PnL | Samples |
|--------|----------|---------|---------|
| STKH | 100.0% | +30.26% | 91 |
| DFNS | 100.0% | +66.58% | 11 (too small) |
| FIEE | 0.0% | -20.06% | 11 (blacklisted) |

### 4. No New Trade Activity This Cycle
All 8 new entries are `_scan` cycle-start events from pre-market (2026-08-03T08:13→08:26). No enter/exit/stop/scale actions. Market opens 9:30 AM ET; scalper is idle during early pre-market.

## Pipeline Health
- Pattern learner script: ✅ exit 0
- Offset tracking: ✅ working
- JSONL parsing: ✅ 0% error rate
- Signal filter (ruffus_filter): ✅ reads latest per-symbol pattern
- Ruflo MCP sync: ❌ not registered in default profile (using Approach A direct wiring)

## Files
- `scripts/pattern_learner.py` — source code (313 lines)
- `scripts/decision_log.py` — decision logging module
- `logs/learned_patterns.jsonl` — pattern output (228 entries, 36,550 bytes)
- `logs/.pattern_learner_offset` — byte offset tracker
- `scripts/analyze_patterns.py` — analysis script created this session