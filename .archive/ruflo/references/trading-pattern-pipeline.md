# Trading Pattern Learning Pipeline (Hermes + Ruflo)

## Overview
Two-script pipeline that extracts trading patterns from decision logs and syncs them to Ruflo AgentDB for neural training and semantic retrieval.

## Scripts

### 1. `scripts/pattern_learner.py`
**Purpose**: Read new entries from `decision_log.jsonl` and `trading_events.jsonl`, compute pattern statistics, append to `logs/learned_patterns.jsonl`.

**Behavior**:
- Tracks byte offsets via `logs/.pattern_learner_offset` (internal) — only processes new data each run
- Outputs: symbol patterns (win_rate, avg_pnl_pct, sample_count, confidence), error rate patterns
- Runs every 15 min via cron (`pattern-learner` job)

**Output format** (JSONL, one pattern per line):
```json
{"type": "symbol_pattern", "symbol": "WLDS", "win_rate": 1.0, "avg_pnl_pct": 108.26, "sample_count": 514, "avg_position_size": 87191.0, "confidence": 0.95, "generated": "2026-07-26T13:53:32.181154+00:00"}
{"type": "error_rate", "error_count": 136, "total_events": 10416, "error_pct": 1.31, "confidence": 0.6, "generated": "2026-07-26T13:53:32.198944+00:00"}
```

### 2. `scripts/ruflo_pattern_sync.py`
**Purpose**: Read new patterns from `learned_patterns.jsonl` (using `logs/.ruflo_sync_offset`), push to Ruflo AgentDB via MCP tools.

**MCP Tools Called** (requires Ruflo MCP enabled in profile config.yaml):
1. `agentdb_pattern_store` — stores pattern in ReasoningBank with namespace `trading_patterns/{type}`, tags, metadata
2. `agentdb_feedback` — records feedback for symbol patterns (win_rate >= 0.6 → positive, <= 0.4 → negative)
3. `agentdb_hierarchical-store` — stores in episodic (symbol_pattern, error_rate) or working tier, 90-day TTL

**Offset tracking**: `logs/.ruflo_sync_offset` stores count of patterns already synced.

## Prerequisites
- Ruflo MCP server enabled in profile's `config.yaml`:
  ```yaml
  mcp_servers:
    ruflo:
      enabled: true
      command: npx
      args: ["-y", "ruflo@latest", "mcp", "start"]
  ```
- Gateway restart or `/reload-mcp` after config change
- Ruflo daemon running with ReasoningBank controller enabled (optional but recommended for hybrid search)

## Cron Integration
```json
{
  "name": "pattern-learner",
  "schedule": "*/15 * * * *",
  "command": "cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23 && python scripts/pattern_learner.py",
  "enabled": true
}
```
Add a second cron job for sync (runs after pattern_learner):
```json
{
  "name": "ruflo-pattern-sync",
  "schedule": "*/15 * * * *",
  "command": "cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23 && python scripts/ruflo_pattern_sync.py",
  "enabled": true
}
```

## Verification
- Check `logs/learned_patterns.jsonl` for new patterns
- Check `logs/.ruflo_sync_offset` matches line count in patterns file
- Run `python scripts/ruflo_pattern_sync.py` manually — should report "Stored N/N patterns in AgentDB"
- Verify in AgentDB: `mcp_ruflo_memory_search(namespace="pattern", query="WLDS")` (fallback when ReasoningBank disabled)

## Known Issues
- **Profile scoping**: Ruflo MCP tools only available in profiles with `ruflo` enabled in config.yaml. Default profile may not have it.
- **ReasoningBank controller**: Disabled by default in Ruflo config. Pattern store falls back to memory_store (search via `memory_search(namespace="pattern")`). Enable in `~/.claude-flow/config.yaml` and restart daemon for hybrid BM25+semantic search.
- **MCP tool availability**: The `mcp_ruflo_*` tools only appear after Hermes session restart or `/reload-mcp` when Ruflo MCP is configured.