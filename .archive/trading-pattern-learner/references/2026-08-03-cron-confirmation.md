# 2026-08-03 02:17 CT Cron Run — Monday, Pattern Learner Clean, Cross-Profile Gap Confirmed

**Pipeline**: Clean — "No new entries since offset 1442583 (file size: 1442583)"

## Key Findings

### 1. Pattern Learner Execution
- `scripts/pattern_learner.py` ran successfully (exit 0)
- Input: `scripts/logs/decision_log.jsonl` at 1,442,583 bytes (5,577 lines)
- Offset tracker: `logs/.pattern_learner_offset` = 1,442,583 bytes
- **Result**: Zero new entries since last run — file size matches tracked offset exactly

### 2. Learned Patterns Status (Unchanged Since 2026-07-30)
`logs/learned_patterns.jsonl` contains 220 lines:
- **26 symbol patterns** — per-symbol win rates, P&L, sample counts
- **1 action distribution** — scan:1,625, enter:821, alert:520, stop:11, reconcile:798, exit:99, skip:987, fill:8
- **1 reasoning keyword** — "gap": 821 occurrences (confidence 0.8)

Notable patterns persist:
| Symbol | Win Rate | Avg P&L% | Enters | Exits | Confidence |
|--------|----------|----------|--------|-------|------------|
| STKH | 100% | +30.26% | 15 | 91 | 0.95 |
| DFNS | 100% | +66.58% | 11 | 1 | 0.85 |
| GSUN | 100% | +43.81% | 6 | 1 | 0.60 |
| FIEE | 0% | -20.06% | 11 | 7 | 0.85 |
| US.GWAV | 0% | -16.85% | 1 | 1 | 0.35 |
| ENTX | 50% | -1.71% | 8 | 2 | 0.70 |

### 3. Critical Cross-Profile Data Gap (NEW CONFIRMATION)
**`trading_events.jsonl` exists in hermes-trading profile** but pattern learner doesn't read it:

| Location | Lines | Status |
|----------|-------|--------|
| `scripts/logs/trading_events.jsonl` (default profile) | NOT FOUND | — |
| `profiles/hermes-trading/scripts/trading_events.jsonl` | **5,487 lines** | **Exists, not consumed** |

The `pattern_learner.py` only processes the default profile's `decision_log.jsonl`. It has no logic to:
- Read from other profile directories
- Maintain separate offset trackers per source
- Merge or namespace patterns by source profile

This means 5,487 lines of trading events from the active hermes-trading profile are **invisible to the pattern learner**.

### 4. System State
| Component | Status |
|-----------|--------|
| Gateway (default) | ✅ Running (PID 4332) |
| Docker (omniroute, germi-api, deriver, redis, db) | ✅ 5/5 healthy |
| Honcho API (8000) | ✅ Up |
| OmniRoute (20128) | ✅ Up |
| Moomoo OpenD (11111) | ✅ Up |
| Fib Station (5000) | ✅ Up (API time endpoint responsive) |
| CopilotKit (4201/4401) | ❌ Down |

### 5. Required Actions
1. **Enhance pattern_learner.py** to accept multiple input sources (main + profile-specific)
2. **Add per-source offset tracking** in `.pattern_learner_offset` (already JSON keyed by source — extend to include hermes-trading path)
3. **Namespace patterns by source** (e.g., add `source_profile: "hermes-trading"` field)
4. **Consider symlink** from `scripts/logs/trading_events.jsonl` → `../profiles/hermes-trading/scripts/trading_events.jsonl` for backward compatibility

## Pattern Learner Path Note (Verified)
- Current code reads `scripts/logs/decision_log.jsonl` (via `SCRIPTS_LOGS = SCRIPTS / "logs"`)
- `decision_log.py` writes to `scripts/logs/decision_log.jsonl` (via `LOG_DIR = Path(__file__).parent / "logs"`)
- Pipeline functional with `scripts/logs/` convention — **no path fix needed**

## Files
- `scripts/pattern_learner.py` — main extraction script
- `scripts/logs/decision_log.jsonl` — 1.44 MB, 5,577 lines (scan entries only since 2026-07-31)
- `logs/learned_patterns.jsonl` — 220 lines, 35.5 KB
- `logs/.pattern_learner_offset` — `{"decision_log": 1442583}`
- `profiles/hermes-trading/scripts/trading_events.jsonl` — 5,487 lines (NOT CONSUMED)