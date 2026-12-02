---
name: trading-pattern-learner
description: Trading pattern learning from decision_log + AgentDB sync.
version: 2.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [trading, patterns, machine-learning, ruflo, agentdb, cron]
    related_skills: [ruflo, momentum-scalping-strategy, automated-trading-bot]
---

# Trading Pattern Learner

> **Canonical source**: `scripts/pattern_learner.py` under Fib Station's live `project_root`.
> **Cron**: every 15 min through `scripts/cron/jobs.json` (job ID `pattern-learner`).
> **Output**: `logs/learned_patterns.jsonl` (append-only, batch-idempotent).
> **Checkpoint**: `logs/.pattern_learner_offset` (JSON byte offsets plus consumed-prefix fingerprints per live source).

## Quick Reference

- **Active project root**: discover with `GET http://127.0.0.1:5000/api/health`; verified 2026-08-16 as `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23`.
- **Script path**: `<project_root>\scripts\pattern_learner.py`.
- **Live inputs**: `desks\alpaca-1\logs\decision_log.jsonl`, `desks\alpaca-1\logs\decision_log_crypto.jsonl`, `desks\alpaca-2\logs\decision_log_acct2.jsonl`, `desks\alpaca-2\logs\decision_log_crypto.jsonl`, and `desks\moomoo\logs\decision_log.jsonl`.
- **Pattern output**: `<project_root>\logs\learned_patterns.jsonl`.
- **Offset file**: `<project_root>\logs\.pattern_learner_offset`, keyed by desk/channel names such as `alpaca-1:equity` and `alpaca-2:crypto`.
- **Ruflo sync offset**: `logs/.ruflo_sync_offset` is a separate plain integer and is not proof of successful MCP publication.
- **Cron verification**: inspect `scripts\cron\runner_state_alpaca-1.json` plus `runner_alpaca-1.log`; do not rely on stale Hermes scheduler IDs.
- **Current reliability status (2026-08-16)**: missing logs return `(rows=[], unchanged_offset)`; truncated logs reset offsets safely; append-before-checkpoint crash retries are deduplicated by deterministic `batch_id`; patterns are account-isolated; the crypto scalper reads latest account-specific symbol patterns as an entry filter.

## Architecture (Two Approaches)

### Approach A — Direct Wiring (No MCP Layer, PREFERRED)
Pattern-learner output read directly by scalper scripts as a signal filter. No MCP calls, no AgentDB dependency.

**Implemented as `ruffus_filter()` in `ruthless-momentum-scalper.py`** (see `references/ruffus-filter-implementation.md`).

```
decision_log.jsonl ─→ pattern_learner.py → learned_patterns.jsonl
                                                 ↓
                                       scalper scripts read at scan time
                                       (signal_filter() function)
```

**How it works:**
- `pattern-learner` cron writes to `logs/learned_patterns.jsonl` every 15min
- Scalper scripts load the JSONL at scan time, cross-reference candidate symbols against stored pattern stats
- `signal_filter(symbol, patterns)` returns a confidence score and skip/priority decision

**Signal filter rules (`ruffus_filter` — wired into ruthless-momentum-scalper.py):**
- `-1.0` → SKIP: 0% win rate with avg PnL < -10% and ≥1 exit (e.g., FIEE: -20%)
- `-0.5` → SKIP: >10 enters with 0 exits (pipeline gap, stale data)
- `0.0` → Neutral: no pattern data, no exits, or low confidence
- `+1.0` → PASS: win rate ≥50% with ≥1 exit (e.g., DFNS: +66%)

**Advantages:**
- No MCP dependency — survives Ruflo restarts
- Works in any profile, even without Ruflo MCP enabled
- Sub-millisecond lookup (JSONL parse + dict lookup)
- Same data visible to `memory_search` when Ruflo IS available

### Approach B — MCP-Based (Full Ruflo AgentDB Sync)
Pushes patterns to Ruflo AgentDB for semantic search and neural training.

```
decision_log.jsonl ─┐
                    ├─→ pattern_learner.py → learned_patterns.jsonl → Ruflo AgentDB
trading_events.jsonl┘                                  ↕
                                              mcp_ruflo_agentdb_pattern_store
                                              mcp_ruflo_agentdb_feedback
                                              mcp_ruflo_agentdb_hierarchical-store
```

## Files

| File | Purpose |
|------|---------|
| `scripts/pattern_learner.py` | Main extraction script — runs as cron |
| `scripts/ruflo_pattern_sync.py` | Push patterns to Ruflo AgentDB via MCP |
| `logs/learned_patterns.jsonl` | Pattern output — append-only |
| `logs/.pattern_learner_offset` | Byte offset tracker (idempotent resume) |
| `logs/.ruflo_sync_offset` | Pattern line count synced to AgentDB (plain integer) |

## pattern_learner.py

Reads the five active desk/channel logs listed in Quick Reference by tracking byte offsets (not line counts — resilient to log rotation). Extracts:

- **Symbol patterns**: account-isolated win rate, realized P&L, and sample count from `booked` round trips
- **Action distribution**: buy/sell/hold/skip/scan frequency
- **Reasoning keyword frequency**: gap, volume, breakout, momentum, etc.
- **Day-of-week patterns**: which days produce more/fewer trades
- **Error rate**: connection timeout ratio
- **Stop analysis**: stops hit vs targets hit vs scales

Uses a deterministic batch ID derived from all source offsets and an account/type/discriminator identity. Reprocessing the same offsets is idempotent across runs, including append-before-checkpoint crash retries.

### Running

```bash
python scripts/pattern_learner.py
```

Output: appends to `logs/learned_patterns.jsonl`. Each pattern has:
```json
{
  "type": "symbol_pattern",
  "symbol": "WLDS",
  "win_rate": 1.0,
  "avg_pnl_pct": 108.3,
  "sample_count": 514,
  "confidence": 0.95,
  "generated": "2026-07-26T..."
}
```

## On-Demand Execution & Output Interpretation

When running the pattern learner manually (or in a cron context), output must be interpreted correctly.

### Step-by-Step Procedure

1. **Verify session/time** — query Fib Station health/time when available and use the active project's configured timezone/session logic. Do not use MSYS `TZ=... date` on this Windows host; its timezone override is unreliable.

2. **Verify live input paths** — call `decision_sources()` or inspect the five desk logs from Quick Reference and compare each byte offset with its current file size.

3. **Run the learner**:
   ```bash
   cd C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23 && python scripts/pattern_learner.py
   ```

4. **Interpret the output** (see below).

5. **Cross-reference with cron status** if output is ambiguous:
   ```bash
   python -c "import json; [print(f\"{j['name']}: status={j.get('last_status')} last_run={j.get('last_run_at')}\") for j in json.load(open('cron/jobs.json'))['jobs'] if j.get('enabled')]"
   ```

> **Note**: In cron sessions, `execute_code` is blocked. Always use `terminal()` with `python -c "..."` for inline analysis. For complex Python, write a temp `.py` file and run via `terminal()`.

### Interpreting "No new entries since offset X/Y"

This message has THREE meanings depending on context:

**Case 1 — Normal Clean (verified)**: Offset X == current file size in bytes for BOTH files. The learner processed all entries on a prior run and the decision logs haven't grown since. **Verification**: `stat -c '%s'` on the log files should return exactly X and Y respectively. This is the expected steady-state during off-hours or between scan cycles.

**Case 2 — Stale-path bug**: Offset X == file size, but it's matching the WRONG file (e.g., repo-root `logs/decision_log.jsonl` at ~319 KB instead of active `scripts/logs/decision_log.jsonl` at ~1.67 MB). The stale file hasn't grown, so offset matches file size, but the active file has new data. **Diagnostic**: compare file sizes. Active: `scripts/logs/decision_log.jsonl` (1.67 MB+). Stale: `logs/decision_log.jsonl` (319 KB). If reported size is ~319 KB, path is wrong.

**Case 3 — Empty/no-data**: Both decision logs exist but contain only `market_status` / `scan` entries (no `enter`/`exit`/`stop` decisions). Offset matches file size but the data is all system heartbeats. Normal during off-hours — no anomalies.

### Idle-But-Clean Verification Checklist

When the learner reports "No new entries since offset X/Y", use this checklist to confirm it's truly idle vs broken:

```bash
# 1. Confirm offset == file size for both logs (exact, not close)
stat -c '%s' scripts/logs/decision_log.jsonl          # should == X
stat -c '%s' scripts/logs/decision_log_acct2.jsonl    # should == Y

# 2. Check the offset file content
cat logs/.pattern_learner_offset  # should show {"decision_log": X, "decision_log_acct2": Y}

# 3. Confirm the file was recently modified (within last few cron cycles)
stat -c '%Y' scripts/logs/decision_log.jsonl          # epoch seconds

# 4. Check that the pattern-learner cron job is healthy
python -c "import json; [print(j['name'], j.get('last_status')) for j in json.load(open('cron/jobs.json'))['jobs'] if 'pattern' in j['name'].lower()]"
# Expected: last_status = 'ok'

# 5. If all checks pass → system is healthy and idle (no new trade data since last cycle)
```

### Pattern Batch Output

After a run that processes entries, the learner appends a batch of patterns to `learned_patterns.jsonl`. Each batch contains 6 pattern types:

| Pattern Type | What to Look For | Anomaly Flag |
|---|---|---|
| `symbol_pattern` | Symbols with enters but 0 exits = positions still open. Win rate 0% with 0 exits = no round-trip completed yet. | Stale symbols with large sample_count but 0 exits |
| `action_distribution` | `scan` and `market_status` dominate off-hours. `enter` count should rise during pre-market. | All scan / zero enter during RTH = crons blocked |
| `reasoning_keyword` | Top keyword should be `gap` (dominant in momentum strategy). | Keywords missing or unexpected |
| `day_of_week` | Should match current day. Monday dominates for multi-day holds. | Mismatched day = timezone or offset issue |
| `error_rate` | Should be 0.00%. Any non-zero = trading script errors. | Non-zero error rate |
| `stop_analysis` | 0 stops + 0 targets + 0 scales = no exits logged yet (open positions). | 100% stop rate (0 targets) = exit logic not firing |

### Market-Status-Only Batches — Normal Steady-State

When the pattern learner's new batch (since last offset) contains **only** `market_status` entries (the cron heartbeat at `symbol: "_system"`, `action: "market_status"`), the output is **0 symbol patterns, 0 reasoning keywords, all-zero stop_analysis**. This is CORRECT, not a bug — the learner filters `_system` symbols from symbol_pattern computation but includes them in aggregate stats. This is the expected steady-state between trade cycles. See `references/market-status-only-batches.md`.

### 2026-08-29 Verified Fixes — Crypto + Overseer Alert
- `crypto_strategy.py:190` ZeroDivision guard (see `crypto-scalping-strategy` skill `references/crypto-strategy-zero-division-fix.md` for patch content: `len(vols)>=3 and len(vols[:-1])>0 and sum(vols[:-1])>0`).
- `crypto_scalper.py` gate logic (line 174 `if not entries_halted:`) already protects scan; weekday_crypto_closed (`line 158`) enforced.
- `overseer_monitor.py`: server-down `ALERT` mechanism added (`line 129-136`: best-effort ping + log signal); `no_stops_acct1` suppressed when `not healthy` (`line 150`) to avoid false alarm during server outage (e.g. real LINKUSD `qty=39.912` position flagged incorrectly).
- Crypto acct-1: active (`log` last entry `2026-08-29T20:16:28+00:00`, 59,221 lines, timestamped via `decision_log.py` line 42 UTC isoformat). Crypto acct-3 (`PA3ZIJ1A7D3B` / `ALPACA_API_KEY_3`): `.env` keys present; `crypto_scalper_state.json` exists (`date 2026-08-28`, `realized_pnl 0.0`, `trades 0`, full-ISO cooldown stamps); "no values" = dashboard card-render/display issue (not missing data).
- Moomoo fully removed: adapter null (`crypto_scalper.py` comments reference `broker_adapters` `ALPACA_CRYPTO_DATA` only; server `CLOUDFLARE_AGENT_ROUTES` maps `moomoo-trade-desk` to retired; health endpoint `moomoo_opend_open` false).

### Pattern File State (2026-08-04)

`learned_patterns.jsonl` grows on every batch output. As of 2026-08-04 21:53 UTC (16:53 CT): **701 total lines**. Contains:

- **200 `symbol_pattern` entries** across **51 unique symbols** (many duplicated across runs — see Pitfalls)
- **121 `action_distribution`** entries (one per run since first deployment)
- **121 `day_of_week`** entries
- **121 `error_rate`** entries
- **121 `stop_analysis`** entries
- **17 `reasoning_keyword`** entries (top: `gap` with declining counts 984→821→12, `volume`, `momentum`)

Top symbol patterns by sample_count:
| Symbol | Win Rate | Avg PnL | Samples | Confidence |
|--------|----------|---------|---------|------------|
| STKH | 100% | +30.3% | 91 | 0.95 |
| AMIX | 0% | 0.0% | 304 | 0.95 |
| NUWE | 0% | 0.0% | 144 | 0.95 |
| CYCU | 0% | 0.0% | 179 | 0.95 |
| GCTK | 0% | 0.0% | 69 | 0.95 |

> The `signal_filter()` / `ruffus_filter()` logic reads only the **latest** entry per symbol, so duplicates do not affect filtering — but they inflate file size and confuse manual inspection.

## ruflo_pattern_sync.py

Reads new patterns from learned_patterns.jsonl and attempts to push them to Ruflo MCP tools:

1. **agentdb_pattern_store** — stores pattern in ReasoningBank with tags and metadata
2. **agentdb_feedback** — records win/loss outcome for symbol patterns (win_rate >= 0.6 = positive feedback, <= 0.4 = negative)
3. **agentdb_hierarchical-store** — stores in episodic tier (symbol/error patterns) or working tier (all others)

### Running

Requires Ruflo MCP server running and accessible:

```bash
python scripts/ruflo_pattern_sync.py
```

If MCP tools are unavailable, patterns remain in learned_patterns.jsonl for deferred sync.

### Cron Setup

Schedule via Hermes cron:

```bash
hermes cron create "Run pattern learner: cd <repo> && python scripts/pattern_learner.py" --schedule "every 15m"
```

The cron prompt should also attempt the ruflo MCP sync if tools are available in that session.

## Pitfalls

### Pattern Learner Active Inventory

**Note**: `.ruflo_sync_offset` reports how many patterns have been "synced" but when Ruflo MCP is not connected, the sync count just advances without actually hitting AgentDB. Offset=20 with no MCP = patterns are file-only. Always check MCP availability before trusting that offset as evidence of successful sync.

### `read_new_lines()` Return Type Bug (Latent)

`read_new_lines()` in `pattern_learner.py` (lines 51-67) has a type annotation and return-value inconsistency:
```python
def read_new_lines(filepath: Path, byte_offset: int) -> list[dict]:  # WRONG annotation
    if not filepath.exists():
        return []  # BUG: bare list, not tuple — causes unpack failure at call site
    ...
    return entries, new_offset  # Actually returns (list[dict], int) tuple
```

**The caller** (lines 249-263):
```python
e1, new_off_1 = read_new_lines(DECISION_LOG, old_offset_1)  # expects tuple
```

**Impact**: If `DECISION_LOG` doesn't exist, `read_new_lines` returns `[]` (bare list), and the unpacking `e1, new_off_1 = []` raises `ValueError: not enough values to unpack (expected 2, got 0)`. In the current environment both log files exist, so this hasn't been triggered — but if either log file is deleted or renamed, the script will crash instead of gracefully handling the missing file.

**Fix needed**: Change `return []` to `return [], byte_offset` (preserve old offset as no-progress), and fix the type annotation to `tuple[list[dict], int]`.

### Duplicate Symbol Patterns — Historical File Bloat, Current Writes Idempotent

Older learner versions emitted repeated symbol snapshots whenever offsets reset; historical duplicates may still remain in `learned_patterns.jsonl`. The current learner derives a deterministic `batch_id` from source checkpoints and deduplicates by account/type/discriminator/batch identity before append. Consumers continue to read the latest account-specific pattern per symbol. Do not destructively rewrite the append-only file during routine maintenance; compact only through an explicit archival/migration workflow.

### Append-Before-Checkpoint Crash Safety — Resolved

The learner appends patterns before saving source checkpoints so a crash cannot advance past unpersisted analytical output. Retry safety is provided by deterministic batch IDs plus `store_patterns()` deduplication: if the process dies after append but before checkpoint save, the next run recomputes the same batch and appends zero duplicates. Source checkpoints also persist content fingerprints for the exact consumed prefix, so same-size log replacement invalidates the old byte offset while ordinary append preserves it.

### Offset File Format Difference

Two different offset files exist but have different formats:
- `logs/.pattern_learner_offset` — **JSON object** keyed by source name, values are byte offsets:
  `{"decision_log": 1787127, "decision_log_acct2": 280977}`
- `logs/.ruflo_sync_offset` — **plain number** (integer): e.g. `20`

`ruflo_pattern_sync.py` reads `.ruflo_sync_offset` as a numeric line count, not byte offsets. Do not confuse the two files when debugging offset state.

### Offset Staleness Detection (2026-08-04)

If `.pattern_learner_offset` shows an offset value **greater than** the current file size, the log file was rotated, truncated, or the offset is tracking a stale path. The learner will report "No new entries since offset X (file size: Y)" where X > Y, but the actual issue is that `f.seek(byte_offset)` jumps past the end of the file and reads nothing.

**Detection**: Compare offset to file size. If offset > file_size, the offset is invalid.
**Fix**: Reset offset to 0 and reprocess:
```bash
echo '{"decision_log": 0, "decision_log_acct2": 0}' > logs/.pattern_learner_offset
python scripts/pattern_learner.py
```

### Cron Job Config Drift Blocks Trading → Zero Patterns

**Symptom**: `pattern_learner.py` runs cleanly but reports "No new entries since offset X" repeatedly. The `decision_log.jsonl` file exists and grows, but only contains `scan` cycle entries — no `enter`/`exit`/`stop`/`scale`/`eject` trade events.

**Root Cause**: Cron jobs get blocked by provider/model drift (global config changes). Pin all cron jobs with explicit `--provider` and `--model` flags at creation time.

### Fib Station Time API Unavailable

**Symptom**: Cron jobs cannot fetch `http://127.0.0.1:5000/api/time` — connection refused (exit code 7).

**Root Cause**: Fib Station server (port 5000) not running. Must be manually launched.

**Workaround**: Use system clock (`date -u && date`) as fallback. Cron prompts should always attempt Fib Station first, then fall back to system clock.

### Decision Log Data Quality (Persistent Issue)

**Status**: Trading scripts log `scan`/`enter`/`alert`/`skip` entries but do NOT consistently log `exit`/`stop`/`scale`/`eject` with PnL data. This produces:
- Many symbols with high enters but 0 exits (open positions not closed in log)
- 100% stop rate (11 stops, 0 targets) on historical data — exit logic may not be logging properly

**Fix needed**: Wire `log_decision(action="exit"|"stop"|"scale"|"eject", pnl_pct=...)` into all position-close paths in scalper scripts.

## References

- `references/decision-log-layout-and-recap.md` — Live multi-desk decision-log locations (Fib `project_root` discovery), per-desk action vocabularies, schema dualism (`data`/`reasoning` vs `details`/`reason`), tolerant JSONL parsing, and the reliable performance-recap method (equity track from `scan` events, NOT pct-bearing closes which undercount heavily)
- `references/ruffus-filter-implementation.md` — Signal filter code wired into ruthless-momentum-scalper.py, signal values, integration points, verification
- `references/pattern-learner-diagnostics-2026-07-26.md` — Session diagnostics: data source state, pattern benchmarks, misinterpretation risk, and fix list
- `references/cron-report-template.md` — Structured report template for cron runs
- `references/2026-07-30-pattern-analysis.md` — Full symbol table, action distribution, stop analysis, critical anomalies
- `references/2026-07-30-backtest-results.md` — Backtest of 21 failed symbols with correct strategy
- `references/2026-07-31-cron-confirmation.md` — Cron run confirmation
- `references/2026-08-02-cron-confirmation.md` — Cron run confirmation (provider/model drift)
- `references/2026-08-04-pattern-learner-fix.md` — Path fix & full reprocess documentation
- `references/2026-08-04-cron-confirmation.md` — Cron run confirmation (path fix verified, duplicate bug confirmed)
- `references/2026-08-04-2153-cron-confirmation.md` — This session: clean run, no new entries, offsets 1787127/280977, 701 patterns cached
- `references/2026-08-04-2251-cron-confirmation.md` — Cron confirmation (22:51 UTC): idle-but-clean verified, offsets match file sizes exactly (1787127/280977), no new decision log entries since last run
- `references/2026-08-05-0616-cron-confirmation.md` — Cron confirmation (06:16 CT): clean idle, offsets 1787127/280977 match file sizes exactly, all new entries are "market closed" skips, 701 patterns cached from 2026-08-04
- `references/market-status-only-batches.md` — What to expect when the pattern learner's new batch contains only market_status entries