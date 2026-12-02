# Cron Run Confirmation — 2026-08-02 12:49 UTC / 07:49 CT

## Pipeline Execution
- **Command**: `cd C:\Users\germi\AppData\Local\hermes && python scripts/pattern_learner.py`
- **Output**: `"No new entries since offset 1442583 (file size: 1442583)"`
- **Status**: ✅ Clean run — no errors, idempotent behavior confirmed

## Data Source State
| File | Size | Lines | Last Entry | Notes |
|------|------|-------|------------|-------|
| `scripts/logs/decision_log.jsonl` | 1,442,583 bytes | 5,577 | 2026-07-31 14:36 CT | Only `scan` entries (equity=-10957.47) |
| `profiles/hermes-trading/scripts/logs/decision_log.jsonl` | 736 bytes | 4 | 2026-07-25 20:45 UTC | Only `scan` entries (equity=750987.42) |
| `logs/learned_patterns.jsonl` | 28,178 bytes | 189 | 2026-07-30 23:53 UTC | 27 symbol patterns + metadata |
| `logs/.pattern_learner_offset` | — | — | `{"decision_log": 1442583}` | Matches file size exactly |

## Root Cause (Unchanged from 2026-08-02 05:02/08:43/11:03/11:20/11:38 UTC runs)
All 5 hermes-trading profile cron jobs remain **blocked by provider/model drift**:
```
RuntimeError: Skipped to prevent unintended spend: global inference config drifted
since this job was created (provider 'xiaomi' -> 'openrouter'; model '...' -> '...')
```

**Affected Jobs** (all `last_status: "error"`):
- `alpaca-position-alert-cycle` (every 1m)
- `alpaca-performance-review` (daily)
- `alpaca-eod-flatten-extended` (every 5m 4-8 PM ET)
- `health-watchdog` (every 15m)
- `ruthless-momentum-scalper` (every 2m Mon-Fri 3-19 ET)

**Impact**: No trade decisions → no new patterns. Pipeline is working correctly (offset-tracked, idempotent) but data source is starved.

## Fib Station Time API
- **Endpoint**: `http://127.0.0.1:5000/api/time`
- **Status**: ❌ Connection refused (exit code 7)
- **Fallback**: System clock (`date -u && date`)
- **Recurring**: 6th consecutive cron run with unavailable Fib Station

## Next Actionable
**Monday 2026-08-04** (market reopens):
1. Pin all 5 hermes-trading cron jobs to current provider/model:
   ```bash
   hermes cronjob update --job-id <JOB_ID> --provider openrouter --model nvidia/nemotron-3-ultra-550b-a55b:free
   ```
2. Ensure Fib Station is running before cron jobs
3. Verify Moomoo OpenD (port 11111) is active
4. Pattern learner will auto-generate patterns once trade entries resume

## Pattern Store Status (Unchanged)
- **Top Winners**: STKH (+30.26%, 100% WR), DFNS (+66.58%, 100% WR), GSUN (+43.81%, 100% WR)
- **Blocklist Candidates (validated by backtest)**: AMIX, NUWE, FIEE, EGG, GSUN, YAAS
- **Keepers**: CYCU, PN, WLDS, BIYA, STAK, NCRA, LVWR, SPRC, ENTX, GCTK, AGRZ, GWAV
- **13 symbols with 0 exits** — open positions or pipeline not capturing round-trips
- **Duplicate symbol issue**: US.AMIX vs AMIX, US.SPRC vs SPRC, etc.

---

**Session Summary**: Pipeline healthy, zero new trade data. Same compound root causes as all prior 2026-08-02 runs. No code changes needed — operational fixes only (cron pinning, Fib Station startup).