# 2026-08-04 — Path Fix NOT Applied to Code (Critical Correction)

## Summary
**Session**: 2026-08-04 08:41 UTC
**Finding**: The path fix documented in `references/2026-08-04-pattern-learner-fix.md` was **never actually applied** to `pattern_learner.py`. The script still reads the stale repo-root `logs/` file.

## Evidence
- Today's run output: `No new entries since offset 319669 (file size: 319669)`
- Offset file (`.pattern_learner_offset`): `{"decision_log": 319669}` — matches stale file size exactly
- Stale file: `logs/decision_log.jsonl` = 319,669 bytes (Aug 3 data only)
- Active file: `scripts/logs/decision_log.jsonl` = 1,672,334 bytes (6,480 lines, current data)
- The reference file claims fix was applied with `DECISION_LOG = SCRIPTS_LOGS / "decision_log.jsonl"` but actual code (lines 24-26) still reads:
  ```python
  LOGS = REPO / "logs"
  DECISION_LOG = LOGS / "decision_log.jsonl"
  ```

## Root Cause
The fix was **documented** in the reference file but the code change was **not committed/applied** to the actual `pattern_learner.py` on disk. This is a documentation/code mismatch.

## Fix Required
In `scripts/pattern_learner.py`, change line 26:
```diff
- DECISION_LOG = LOGS / "decision_log.jsonl"
+ DECISION_LOG = SCRIPTS_LOGS / "decision_log.jsonl"
```
Then reset offset:
```bash
echo '{"decision_log": 0}' > logs/.pattern_learner_offset
```

## Prevention: Offset Validation
Add sanity check in `load_offset()` or `read_new_lines()`:
```python
if byte_offset > filepath.stat().st_size:
    print(f"WARNING: Offset {byte_offset} exceeds file size {filepath.stat().st_size}, resetting to 0")
    return 0
```
This would have caught this bug immediately — the offset (319,669) equals the stale file size, but exceeds the active file's offset, which should trigger a warning.

## Idempotency Bug (Still Present)
`learned_patterns.jsonl` has 510 lines but only ~58 unique symbol patterns — 26 duplicates (44.8%). Each offset reset re-emits all historical patterns. Fix: dedup in `compute_symbol_patterns()` before appending.