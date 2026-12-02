# EOD Pipeline Reliability

Scripts and patterns for the end-of-day reporting pipeline (runs as `no_agent=true` cron).
Discovered during 2026-07-05 (Sunday) session when all 3 scripts returned silently.

## Pipeline Scripts

The EOD pipeline runs 3 scripts sequentially:

1. `trade-outcome-tracker.py --summary` — All-time trade summary
2. `scanner-performance.py` — Scanner attribution & win-rate
3. `ruflo-pattern-learner.py` — Pattern extraction from outcomes

## Known Gaps (2026-07-05)

### 1. `trade-outcome-tracker.py --summary` silent on weekends/holidays

**Root cause**: The script fetches fills from Alpaca API for the last 1 day (line 247-248)
**before** entering summary mode. If there are zero fills (weekend, holiday, market closed):

```
lines 255-262:
  if not isinstance(fills, list) or len(fills) == 0:
      return  # Silent if no trades
  ...
  if not round_trips:
      return  # Silent if no completed round trips
```

The `--summary` flag only takes effect AFTER the API fetch succeeds. On a Sunday,
no fills = silent exit, even though `trade_outcomes.json` has 572 trades of data.

**Fix pattern**: Restructure so `--summary` mode reads `trade_outcomes.json` directly
and only uses the Alpaca API to append NEW fills:

```python
if "--summary" in sys.argv:
    outcomes = load_outcomes()
    if outcomes["trades"]:
        stats = compute_stats(outcomes["trades"])
        # print summary from local file
        return  # Don't need API at all
```

### 2. `learned_patterns.json` has 15 malformed entries

**Root cause**: The `ruflo-pattern-learner.py` appends pattern records that include
optimization entries (`date`, `win_rate`, `total_pnl`, `parameter_suggestions`) without
the required `type`/`condition` fields. 15 of 25 entries in `learned_patterns.json`
(2026-07-05) are `condition: ?` / `type: ?` noise objects.

These are actually optimization snapshots that leaked into the patterns array from a
different writer (possibly `scanner-auto-optimizer.py` or a manual session).

**Fix pattern**: Add a validation filter before appending:

```python
def _is_valid_pattern(p):
    """Only store properly typed patterns, not optimization records."""
    return bool(p.get("type")) and bool(p.get("condition")) and p["condition"] != "?"
```

Also add a cleanup step on load to remove orphaned entries:

```python
patterns["patterns"] = [p for p in patterns.get("patterns", []) if _is_valid_pattern(p)]
save_json(PATTERN_FILE, patterns)  # auto-clean on boot
```

### 3. EOD Pipeline Has No Consolidated Fallback

The 3-script pipeline has no coordinator. When ALL 3 are silent (which happens on
weekends/holidays), the cron delivers nothing. A consolidated `eod_report.py` was
written and run manually during the 2026-07-05 session that:

- Reads `trade_outcomes.json` directly (no API dependency)
- Extracts all-time + recent 7d stats
- Computes day-of-week breakdown from stored data
- Reads `learned_patterns.json` for pattern summary
- Merges with `scanner-performance.py` output if available

**Recommended fix**: Either:
A. Make each script resilient to "no fills today" (fall back to local file), OR
B. Create a single `eod-report.py` orchestrator that runs all 3 in sequence with
   a local-file fallback for each

### 4. Scanner Attribution Data Staleness

`scanner_log.json` was last modified 2026-06-30, while `trade_outcomes.json`
has trades through 2026-07-02. This means trades from Jul 1-2 lack scanner
attribution in the log, showing as "unknown" in scanner-performance.py output.

**Check**: Verify the scanner_log.json is being updated by the entry-point
scanner scripts. The `log_scanner_signal()` call in `stock-gapper-trader.py`
may not be firing.

## Day-of-Week Stats (2026-07-05, 572 trades)

| Day | Trades | WR | P&L |
|-----|--------|----|-----|
| Monday | 107T | 28.0% | -$5,704.81 |
| Tuesday | 41T | 12.2% | -$6,477.42 |
| Wednesday | 319T | 52.0% | -$4,939.13 |
| Thursday | 34T | 38.2% | -$3,730.88 |
| Friday | 71T | 23.9% | -$2,672.00 |

Note: Wednesday has 52% WR with 319 trades but still negative P&L (-$4.9K) —
the wins are smaller than the losses on that day. Friday is the least-bad
P&L day despite 23.9% WR.
