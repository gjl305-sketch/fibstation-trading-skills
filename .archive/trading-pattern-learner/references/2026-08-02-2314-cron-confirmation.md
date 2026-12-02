# 2026-08-02 23:14 CT Cron Confirmation — Pattern Learner Pipeline

**Session Type**: Cron job (no user present)
**Pipeline**: Clean — `pattern_learner.py` exit code 0

## Execution Summary

| Metric | Value |
|--------|-------|
| **Timestamp** | 2026-08-02 23:14:14 CT |
| **Script** | `scripts/pattern_learner.py` |
| **Exit code** | 0 (clean) |
| **Input** | `scripts/logs/decision_log.jsonl` (5,577 lines, 1.44 MB) |
| **Offset** | 1,442,583 bytes (matches file size — no new data) |
| **Output** | `logs/learned_patterns.jsonl` (220 lines, 35 KB) — unchanged |

## Key Findings

### 1. No New Trade Decisions Since 2026-07-27
- `decision_log.jsonl` last trade decision: 2026-07-27 (enter/alert/scan entries only)
- Since 2026-07-31: **only `scan` cycle entries** (equity snapshots every 2 min)
- **Zero `enter`/`exit`/`stop`/`scale`/`eject` events** since July 27
- Pattern learner correctly reports "No new entries since offset 1442583"

### 2. Trading Scripts Not Running
- Process list: Only Fib Station (2x Python) + Hermes gateway (2x Python)
- **No `ruthless-momentum-scalper.py` process**
- **No `moomoo-ruthless-scalper.py` process**
- **No `crypto-ruthless-scalper.py` process**

### 3. All 5 Hermes-Trading Cron Jobs Blocked by Provider/Model Drift
| Job | Schedule | Last Run | Status | Error |
|-----|----------|----------|--------|-------|
| `alpaca-position-alert-cycle` | every 1m | 2026-08-02 22:53 | error | RuntimeError: provider 'xiaomi' → 'openrouter' |
| `alpaca-performance-review` | daily | 2026-08-02 23:05 | error | RuntimeError: model drift |
| `alpaca-eod-flatten-extended` | every 5m (4-8 PM ET) | — | error | RuntimeError: config drifted |
| `health-watchdog` | every 15m | — | error | RuntimeError: config drifted |
| `ruthless-momentum-scalper` | every 2m Mon-Fri 3-19 ET | — | error | RuntimeError: config drifted |

**Root Cause**: Global provider/model changed from `xiaomi`/`nvidia/nemotron-3-ultra-550b-a55b:free` to `openrouter`/`nvidia/nemotron-3-ultra-550b-a55b:free`. Jobs are unpinned → Hermes blocks execution.

### 4. Independent Breakages Identified
- **Moomoo scalper**: Syntax error in `moomoo-ruthless-scalper.py` (separate from cron drift)
- **Crypto scalper**: Alpaca 401 auth failure (invalid paper credentials for crypto account)
- **Fib Station time API**: Unavailable (connection timeout) — 12th consecutive cron run with this issue until 19:12 CT when it became available briefly

### 5. Sunday — Weekday-Only Schedules Inactive
- `ruthless-momentum-scalper` cron: Mon-Fri only (3-19 ET)
- Today is Sunday → schedule would not fire even if jobs were pinned
- Next actionable window: **Monday 2026-08-04 03:00 ET**

## Pattern State (Unchanged Since 2026-07-30)

| Symbol | Win Rate | Avg PnL% | Sample | Exits | Status |
|--------|----------|----------|--------|-------|--------|
| STKH | 100% | +30.3% | 91 | 91 | Reconciliation artifact |
| DFNS | 100% | +66.6% | 11 | 1 | Single win |
| GSUN | 100% | +43.8% | 6 | 1 | Single win |
| ENTX | 50% | -1.7% | 8 | 2 | 1W/1L |
| FIEE | 0% | -20.1% | 11 | 7 | **TOXIC — 7 stops, 0 wins** |
| LVWR | 0% | -2.4% | 10 | 1 | 1 loss |
| 13 symbols | 0% | 0% | 2-279 | 0 | **Zero exits — open positions** |

**Stop rate anomaly persists**: 11 stops hit, 0 targets, 0 scales → 100% stop rate (contradicts 30% target / 50% scale-out strategy)

## Required for Monday 2026-08-04

1. **Pin 5 cron jobs** to `openrouter` / `nvidia/nemotron-3-ultra-550b-a55b:free`
2. **Fix Moomoo syntax error** in `moomoo-ruthless-scalper.py`
3. **Wire crypto credentials** for Alpaca crypto account (PK36)
4. **Verify exit logging** — wire `log_decision(action="exit"|"stop"|"scale"|"eject", pnl_pct=...)` into all position-close paths
5. **Ensure Fib Station is running** before market open (auto-start or watchdog)

## Files Referenced

- `scripts/pattern_learner.py` — extraction script (clean run)
- `scripts/logs/decision_log.jsonl` — 5,577 lines, only scan entries since 2026-07-31
- `logs/learned_patterns.jsonl` — 220 lines, 23 symbol patterns unchanged
- `logs/.pattern_learner_offset` — `{"decision_log": 1442583}`
- `cron/jobs.json` — pattern-learner job (id: 57a3482e18fd), enabled, every 15m