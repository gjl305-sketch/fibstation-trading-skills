# 2026-08-02 18:25 UTC / 13:25 CT — Pattern Learner Cron Confirmation

**Run Time**: 2026-08-02T18:25:59Z (13:25 CT) — Market CLOSED (Sunday)
**Script**: `python scripts/pattern_learner.py` — Exit 0, clean
**Source**: Fib Station `/api/time` — UTC 18:25:59, CT 13:25:59, ET 14:25:59

## Data Source State

| File | Size | Lines | Status |
|------|------|-------|--------|
| `scripts/logs/decision_log.jsonl` | 1,442,583 bytes | 5,577 | **UNCHANGED** since 2026-07-31 — only scan entries |
| `scripts/logs/.pattern_learner_offset` | 25 bytes | — | `{"decision_log": 1442583}` — matches file size exactly (EOF) |
| `logs/learned_patterns.jsonl` | 28,178 bytes | 189 | **UNCHANGED** — 23 symbol patterns + repeated metadata per cron run |
| `scripts/logs/trading_events.jsonl` | — | — | NOT FOUND |

## Pattern Learner Output

```
No new entries since offset 1442583 (file size: 1442583)
```

**New patterns generated**: 0
**Reason**: Offset already at EOF — no new decision_log entries since last run (2026-08-02 12:15 CT / 17:15 UTC)

## Symbol Patterns (Static Since 2026-07-30)

| Symbol | Win Rate | Avg P&L% | Enters | Exits | Confidence | Notes |
|--------|----------|----------|--------|-------|------------|-------|
| FIEE | 0% | -20.06% | 11 | 7 | 0.85 | **TOXIC — 7 stops, 0 wins** |
| DFNS | 100% | +66.58% | 11 | 1 | 0.85 | 1 win only — small sample |
| STKH | 100% | +30.26% | 15 | 91 | 0.95 | Likely reconciliation artifacts |
| ENTX | 50% | -1.71% | 8 | 2 | 0.70 | 1W/1L |
| LVWR | 0% | -2.40% | 10 | 1 | 0.80 | 1 loss |
| AMIX | 0% | 0% | 279 | 0 | 0.95 | **Zero exits** — open positions |
| NUWE | 0% | 0% | 134 | 0 | 0.95 | **Zero exits** |
| CYCU | 0% | 0% | 169 | 0 | 0.95 | **Zero exits** |
| GCTK | 0% | 0% | 69 | 0 | 0.95 | **Zero exits** |
| EGG | 0% | 0% | 37 | 0 | 0.95 | **Zero exits** |
| NCRA | 0% | 0% | 14 | 0 | 0.95 | **Zero exits** |
| SPRC | 0% | 0% | 15 | 0 | 0.95 | **Zero exits** |
| BIYA | 0% | 0% | 13 | 0 | 0.95 | **Zero exits** |

**13 symbols with 772 enters and 0 exits** — positions not closed in log (pipeline gap)

## Root Cause: Trading Scripts Not Running

**All 5 hermes-trading profile cron jobs BLOCKED by provider/model drift:**

| Job | Schedule | Error |
|-----|----------|-------|
| `ruthless-momentum-scalper` | every 2m Mon-Fri 3-19 ET | `RuntimeError: Skipped to prevent unintended spend: global inference config drifted...` |
| `alpaca-position-alert-cycle` | every 1m | Same drift error |
| `alpaca-performance-review` | daily | Same drift error |
| `alpaca-eod-flatten-extended` | every 5m 4-8 PM ET | Same drift error |
| `health-watchdog` | every 15m | Same drift error |

**Drift**: `xiaomi`/`nvidia/nemotron-3-ultra-550b-a55b:free` → `openrouter`/`openrouter/free` (unspecified model)

**Fix Required** (unchanged since 2026-08-02 05:02 UTC):
```bash
hermes cronjob update --job-id <JOB_ID> --provider openrouter --model nvidia/nemotron-3-ultra-550b-a55b:free
```

## Infrastructure Issues (Persistent)

1. **Fib Station time API** — 11th consecutive run unavailable (port 5000 down). Fallback: system clock.
2. **Moomoo OpenD** — Not running (manual start required).
3. **decision_log.jsonl** — Only scan entries since 2026-07-31. No `enter`/`exit`/`stop`/`scale`/`eject` events.

## Next Actionable Window

**Monday 2026-08-04** (market reopens):
1. Pin all 5 hermes-trading cron jobs to `openrouter`/`nvidia/nemotron-3-ultra-550b-a55b:free`
2. Start Fib Station (port 5000) + Moomoo OpenD (port 11111)
3. Verify `ruthless-momentum-scalper` cron fires and logs trade decisions
4. Pattern learner will then process new `enter`/`exit`/`stop` events

## Blocklist Validation (Backtest-Confirmed)

| Symbol | Backtest Result | Action |
|--------|-----------------|--------|
| AMIX | -13.9% avg, 0/1 win | **BLOCK** |
| NUWE | -10.1% avg, 0/4 wins | **BLOCK** |
| FIEE | -11.5% avg, 0/1 win | **BLOCK** |
| EGG | -5.9% avg, 0/3 wins | **BLOCK** |
| GSUN | -5.7% avg, 2/6 wins | **BLOCK** (breakeven at best) |
| YAAS | -7.6% avg, 1/3 wins | **BLOCK** |

## Files
- `scripts/pattern_learner.py` — extraction script
- `logs/learned_patterns.jsonl` — pattern output (append-only)
- `logs/.pattern_learner_offset` — byte offset tracker (JSON)
- `scripts/logs/decision_log.jsonl` — trade decision source (starved)