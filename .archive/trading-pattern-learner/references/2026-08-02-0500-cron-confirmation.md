# 2026-08-02 05:00 CT Cron Run — Pattern Learner Pipeline

## Pipeline Execution
- **Script ran clean**: `python scripts/pattern_learner.py` → exit code 0
- **Output**: `"No new entries since offset 1442583 (file size: 1442583)"`
- **Fib Station `/api/time`**: Unavailable (connection refused, 60s timeout)

## Root Cause: Wrong Log Path (Still Unfixed in Code)
The pattern learner reads from **`scripts/logs/decision_log.jsonl`** (root profile), but trading scripts write to **`profiles/hermes-trading/scripts/logs/decision_log.jsonl`**.

| Location | Exists? | Entries | Last Write |
|----------|---------|---------|------------|
| `scripts/logs/decision_log.jsonl` | ✅ Yes | 5,577 lines, 1.44MB | 2026-07-31+ (scan only) |
| `profiles/hermes-trading/scripts/logs/decision_log.jsonl` | ✅ Yes | 4 lines | 2026-07-25 (scan only) |
| `profiles/default/scripts/logs/decision_log.jsonl` | ❌ No | — | — |

**Critical**: The skill documents a path fix from "2026-08-02 19:47 CT" but the actual `pattern_learner.py` code still has:
```python
SCRIPTS_LOGS = SCRIPTS / "logs"
DECISION_LOG = SCRIPTS_LOGS / "decision_log.jsonl"  # Still points to scripts/logs/
```
The fix (`DECISION_LOG = LOGS / "decision_log.jsonl"` where `LOGS = REPO / "logs"`) has **not been applied to the file**.

## Learned Patterns Status
- **`learned_patterns.jsonl`**: 220 lines, last generated **2026-07-30**
- **Patterns**: 27 symbol patterns + action distribution + reasoning keywords
- **Notable symbols**: STKH (100% WR, +30%), DFNS (100% WR, +66%), GSUN (100% WR, +43%), FIEE (0% WR, -20%)
- **No new patterns since July 30** — pipeline has been processing empty/wrong data

## Blocker: Cron Jobs Stopped by Provider/Model Drift
All 5 hermes-trading profile cron jobs are failing with:
```
RuntimeError: Skipped to prevent unintended spend: global inference config drifted since this job was created (provider 'xiaomi' -> 'openrouter'; model '...' -> '...')
```

Affected jobs (all `last_status: "error"`):
- `alpaca-position-alert-cycle` (every 1m)
- `alpaca-performance-review` (daily)
- `alpaca-eod-flatten-extended` (every 5m 4-8 PM ET)
- `health-watchdog` (every 15m)
- `ruthless-momentum-scalper` (every 2m Mon-Fri 3-19 ET)

**Impact**: No trade decisions = no new patterns. The learner is working correctly (idempotent, offset-tracked) but the data source is starved.

## Required Fixes for Monday 2026-08-04
1. **Pin 5 cron jobs** to current provider/model:
   ```bash
   hermes cronjob update --job-id <JOB_ID> --provider openrouter --model nvidia/nemotron-3-ultra-550b-a55b:free
   ```
2. **Fix pattern_learner.py path** to read from hermes-trading profile:
   ```python
   DECISION_LOG = REPO / "profiles" / "hermes-trading" / "scripts" / "logs" / "decision_log.jsonl"
   ```
3. **Fix Moomoo scalper syntax error** (independent breakage)
4. **Wire crypto credentials** for crypto scalper (independent breakage)
5. **Verify decision_log exit logging** in all scalper scripts (exit/stop/scale/eject with pnl_pct)

## Anomalies Confirmed Persistent
1. **Stop rate = 1.0** — 11 stops hit, 0 targets, 0 scales (contradicts germ-strategy: 5% limit stops, 30% targets, 50% scale at +8-10%)
2. **FIEE toxic** — 7 stops, 0 wins, -20.06% avg P&L, confidence 0.85
3. **13 symbols with 0 exits** — AMIX (279), NUWE (134), CYCU (169), GCTK (69), EGG (37), NCRA (14), SPRC (15), BIYA (13), STAK (2), WLDS (2), LVWR (10), ENTX (8), DFNS (11)
4. **Duplicate symbols** — US.AMIX vs AMIX, US.CYCU vs CYCU, US.SPRC vs SPRC, US.GSUN vs GSUN, US.NCRA vs NCRA, US.AGRZ vs AGRZ, US.GWAV vs GWAV
5. **Backtest-verified blocklist** — AMIX, NUWE, FIEE, EGG, GSUN, YAAS fail even with correct strategy

## Files
- `scripts/pattern_learner.py` — Main extraction script (path bug unfixed)
- `scripts/decision_log.py` — Root profile logger (writes to repo-root logs/)
- `profiles/hermes-trading/scripts/decision_log.py` — Trading profile logger (writes to profile logs/)
- `logs/learned_patterns.jsonl` — Pattern output (220 lines, stale since 2026-07-30)
- `logs/.pattern_learner_offset` — Byte offset tracker: `{"decision_log": 1442583}`