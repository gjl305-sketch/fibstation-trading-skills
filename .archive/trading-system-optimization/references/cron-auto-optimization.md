# Cron-Driven Auto-Feed from Self-Improvement Loop

How the self-improvement loop engine (in `automated-trading-bot/scripts/self_improvement_loop.py`) feeds trade outcomes into the daily parameter optimizer pipeline.

## Data Flow

```
Trade Execution (ross-scalper / crypto-scalper)
  → trade_outcomes.json (append-only round-trips)
    → self_improvement_loop.py (every 6h, learns)
      → learned_patterns.json (running avg P&L, WR per scanner)
      → optimization_log.jsonl (threshold suggestions)
    → scanner-auto-optimizer.py (daily 4PM)
      → optimization_report_YYYY-MM-DD.txt
      → AgentDB pattern store (via next Hermes session)
      → Ruflo semantic search index
      → Telegram delivery
```

## Sync Contract

The loop writes `learned_patterns.json` with this shape:

```json
{
  "patterns": [
    {
      "scanner": "gap-scanner",
      "gap_pct": 8.5,
      "rel_vol": 3.2,
      "avg_pnl": 0.042,
      "n": 7,
      "win_rate": 0.714,
      "first_seen": "2026-06-28T22:43:00"
    }
  ],
  "last_update": "2026-06-28T22:43:00",
  "iteration": 1
}
```

The daily auto-optimizer reads this file on its 4PM ET cron tick and:
1. Aggregates patterns by scanner
2. Computes per-scanner WR and avg PnL
3. Suggests threshold adjustments based on WR bands (see table in SKILL.md)
4. Stores findings to AgentDB under `scanner:optimization:YYYY-MM-DD`

## Activation Rules

| WR Band | Action | Confidence Floor |
|---------|--------|-----------------|
| < 30% (≥3 trades) | Tighten min-gap/min-volume | n≥3 |
| 30-60% | Hold current params | any |
| > 60% (≥3 trades) | Loosen slightly or size up | n≥3 |

These rules match the `optimize_phase()` in `self_improvement_loop.py` — keep them in sync manually if either changes.

## Pitfall: Cross-Session File Handoff

`self_improvement_loop.py` is a `no_agent=true` cron job → it CANNOT call MCP tools (AgentDB, memory, etc.). It writes to flat JSON files. The NEXT Hermes LLM session must ingest these files:

1. On boot: check `scripts/logs/optimization_log.jsonl` for new entries since last AgentDB sync
2. For each new entry: `mcp_ruflo_memory_store(namespace="trading", key="optimization:<timestamp>", value=<entry>)`
3. For pattern updates: `mcp_ruflo_agentdb_pattern_store(type="trading", pattern=<pattern_json>, confidence=<win_rate>)`
4. Track last sync in `context-notes.md` → `## Self-Improvement Loop Engine` section

**Why**: Cron scripts run without LLM context. They produce data; sessions consume data to update the semantic layer.

## Performance Baseline (2026-06-28)

- 20 patterns learned from 28 historical round-trips
- Overall WR: 17.9% (historical — dominated by Wednesday 0% WR trades)
- Per-scraper patterns: gap-scanner strongest, options weakest
- Loop verdict on first run: READY (3/3 scanners pass, 6/6 tests pass)
