# Market-Status-Only Batches — Normal Steady-State Behavior

> **When**: Pattern learner processes new decision_log entries that are ALL `action: "market_status"`.
> **Where**: `logs/decision_log.jsonl` entries with `symbol: "_system"` and `action: "market_status"`, written by the `market-status-heartbeat` cron every ~2 minutes.

## What It Means

When a cron run's new batch (tracked by `.pattern_learner_offset`) contains **only** `market_status` entries, the pipeline correctly produces:

- **0 symbol_pattern entries** — market_status entries have `symbol: "_system"` which the learner filters out (`compute_symbol_patterns()` skips `if not sym or sym == "_system"`)
- **0 reasoning_keyword entries** — market_status entries have no reasoning text to keyword-scan
- **action_distribution** showing `{"market_status": N}` where N = count of heartbeat entries in the batch
- **day_of_week** reflecting the current trading day
- **error_rate = 0.00%** — monitoring entries, not trade decisions
- **stop_analysis: all zeros** — no exits/stops/targets

## Example (2026-08-04 18:20 CT cron run)

```
New entries processed: 17
Symbol patterns: 0          ← CORRECT, not a bug
Action distribution: {'market_status': 17}
Top keywords: []             ← CORRECT, not a bug
Day of week: {'Tuesday': 17}
Error rate: 0.00% (0/17)
Stop analysis: stops=0 targets=0 scales=0
```

## Distinguish Normal vs. Anomalous

| Scenario | Symbol patterns | Action distribution | stop_analysis | Meaning |
|---|---|---|---|---|
| **market_status-only (normal)** | 0 | market_status only | zeros | No trades executed since last run — expected steady-state |
| **Trade activity present** | >0 | enter/exit/scan mix | >0 stops/targets | New trade outcomes were processed |
| **Offset bug / stale file** | N/A | "No new entries since offset X (file size: X)" | N/A | Learner reading wrong file or offset > file size |
| **Data quality issue** | 0 or low win_rate | scan dominates, no enter | stops=0 targets=0 | Scripts running but not executing trades |

## Quick Verification

If you see "0 symbol patterns" in a run:

```bash
python -c "
import json
from collections import Counter
entries = [json.loads(l) for l in open('logs/decision_log.jsonl') if l.strip()]
print(Counter(e.get('action') for e in entries[-20:]))
"
```
- If all `market_status` → **NORMAL**. No action needed.
- If `scan` dominates with no `enter` → trading scripts running but not executing trades.
- If "No new entries since offset X" → check path bug (see pattern-learner-diagnostics reference).

## Heartbeat Frequency

The `market-status-heartbeat` cron writes one `market_status` entry every ~2 minutes during active market hours. A 15-minute pattern-learner cron run typically processes 7-8 heartbeat entries per cycle. A batch of 17 (as on 2026-08-04) indicates either a longer gap since last run or multiple sources.