# Pattern Learner Cron Confirmation — 2026-08-04 21:53 CT

## Run Summary

| Field | Value |
|-------|-------|
| **Timestamp (UTC)** | 2026-08-04T21:53:43Z |
| **Timestamp (CT)** | 2026-08-04T16:53:43 CT |
| **Timestamp (ET)** | 2026-08-04T17:53:43 ET |
| **Weekday** | Tuesday |
| **Market session (ET)** | Post-market |
| **Script** | `python scripts/pattern_learner.py` |
| **Working dir** | `C:\Users\germi\AppData\Local\hermes` |
| **Exit code** | 0 (clean) |

## Script Output

```
No new entries since offsets 1787127/280977 (acct1 size: 1787127, acct2 size: 280977)
```

## Verification

| Check | Result |
|-------|--------|
| Offset == file size (acct1) | ✅ 1,787,127 == 1,787,127 |
| Offset == file size (acct2) | ✅ 280,977 == 280,977 |
| Both decision log files exist | ✅ `scripts/logs/decision_log.jsonl` + `decision_log_acct2.jsonl` |
| Fib Station time API | ✅ Available (port 5000) |
| Cron job `pattern-learner` | ✅ last_status = 'ok', last_run = 16:37:41 CT |
| Docker services | ✅ 5/5 healthy (omniroute, honcho-api, deriver, redis, database) |
| Moomoo OpenD (:11111) | ✅ UP |

## Interpretation

**Case 1 — Normal Clean (verified).** Both offsets exactly match the current file sizes for both decision logs. The pattern learner processed all entries on the prior run (16:37 CT) and the decision logs have not grown since. This is the expected steady-state during post-market hours on a Tuesday — the trading crons are Mon-Fri 9-19 ET only, and it is currently 17:53 ET (post-market, no active trading session generating new decisions).

## Pattern File State

- **Total lines**: 701
- **Symbol patterns**: 200 (51 unique symbols — 149 duplicates from offset resets)
- **Metadata entries**: 501 (action_distribution, day_of_week, error_rate, stop_analysis — one set per cron run)
- **Reasoning keywords**: 17 entries (top: `gap`)

Top symbol patterns:
| Symbol | Win Rate | Avg PnL | Samples |
|--------|----------|---------|---------|
| STKH | 100% | +30.3% | 91 |
| AMIX | 0% | 0.0% | 304 |
| CYCU | 0% | 0.0% | 179 |
| NUWE | 0% | 0.0% | 144 |
| GCTK | 0% | 0.0% | 69 |

## Conclusion

Pipeline ran **clean**. No errors. No new data to process. System healthy and idle. Ready for next tick at 16:48 CT.

## Known Persistent Issues (Unchanged)

1. **Duplicate symbol patterns** (200 entries / 51 unique) — no dedup after offset reset
2. **`read_new_lines` return type bug** — latent crash if decision log file is missing
3. **Exit PnL schema gaps** — `exit`/`stop`/`scale`/`eject` entries sometimes lack PnL fields
