# Pattern Learner Pipeline

Continuous learning pipeline that extracts trading patterns from live trading data and stores them for neural training.

## Architecture

```
trading_event_daemon.py → trading_events.jsonl
ruthless_scalper.py     → decision_log.jsonl (via scripts/decision_log.py)
                                ↓
                     scripts/pattern_learner.py  (cron: every 15m)
                                ↓
                     logs/learned_patterns.jsonl
                                ↓
                     scripts/ruflo_pattern_sync.py  (when MCP connected)
                                ↓
                     Ruflo AgentDB: agentdb_pattern_store
                                    agentdb_feedback
                                    agentdb_hierarchical-store
```

## Files

| File | Location | Purpose |
|------|----------|---------|
| `pattern_learner.py` | `scripts/pattern_learner.py` | Reads JSONL, computes patterns, writes to file |
| `ruflo_pattern_sync.py` | `scripts/ruflo_pattern_sync.py` | Pushes file patterns → Ruflo AgentDB via MCP |
| `learned_patterns.jsonl` | `logs/learned_patterns.jsonl` | Pattern store (append-only JSONL) |
| `.pattern_learner_offset` | `logs/.pattern_learner_offset` | Byte offsets for incremental processing |

## Data Sources

### decision_log.jsonl (via scripts/decision_log.py)
Format: `ts, scan_id, symbol, action, reasoning, data, level2`
Written by: ruthless-momentum-scalper.py, moomoo-ruthless-scalper.py
Location: `scripts/logs/decision_log.jsonl`

**⚠️ Known Issue (2026-07-26):** As of 2026-07-26, `decision_log.jsonl` does NOT exist at `scripts/logs/decision_log.jsonl`. The `decision_log.py` module exists but is not wired into live scalper scripts. The learner is currently processing `trading_events.jsonl` instead, which is dominated by moomoo_poll position snapshots — producing misleading 0%/100% win rates. See `trading-pattern-learner` skill's `references/pattern-learner-diagnostics-2026-07-26.md` for details.

### trading_events.jsonl
Format: Arbitrary JSONL from trading-event-daemon.py (types: startup, connected, error, positions, trade_update)
Location: `trading_events.jsonl` at repo root

## Pattern Types Extracted

| Type | What it captures | Confidence |
|------|-----------------|-----------|
| `symbol_pattern` | Symbol win rate, avg P&L, position size | 0.3 + 0.05×sample_count (max 0.95) |
| `action_distribution` | Count of buy/sell/enter/exit decisions | 0.5 |
| `reasoning_keyword` | Gap/volume/float/breakout keyword frequency | 0.3 + 0.03×count (max 0.8) |
| `day_of_week` | Trading activity by day | 0.4 |
| `error_rate` | Alpaca/Moomoo connection error rate | 0.6 |

## Cron

- Name: `pattern-learner`
- Schedule: Every 15 minutes
- Type: Hermes cron (LLM-driven, not no_agent)
- Reads new data only (byte-offset tracked)
- Reports summary of new patterns each run

## Ruflo Integration

When the ruflo MCP server is connected (via `mcp_ruflo_*` tools), `ruflo_pattern_sync.py` performs:
1. `agentdb_pattern_store` — store pattern with tags + metadata in ReasoningBank
2. `agentdb_feedback` — record win/loss feedback (1.0 for WR≥60%, 0.0 for WR≤40%)
3. `agentdb_hierarchical-store` — episodic tier for symbol patterns, working tier for keywords

If MCP tools are unavailable, patterns accumulate in `learned_patterns.jsonl` until sync is run.