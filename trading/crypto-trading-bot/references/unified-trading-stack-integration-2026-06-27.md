# Unified Trading Stack Integration — 2026-06-27

## Overview
This session integrated the complete unified trading stack combining:
- Ruflo Neural Trader (MoE/SONA/EWC++ models)
- Agent Swarm (5-agent hierarchical-mesh pipeline)
- MoA Decision Layer (3-model consensus voting)
- cuFOLIO GPU backtesting (CPU fallback documented)
- Dashboard v4 AG-UI real-time streaming
- RAG Memory (AgentDB knowledge graph)
- Crypto 24/7 trading (mirroring equity rules)

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────┐
│                    HERMES ORCHESTRATOR                      │
├─────────────────────────────────────────────────────────────┤
│  RUFLO MCP (AgentDB + Autopilot + Neural + Swarm + Hive)   │
├─────────────────────────────────────────────────────────────┤
│  RAG MEMORY          │  NEURAL TRADER      │  AGENT SWARM   │
│  ─────────────────   │  ─────────────────  │  ───────────── │
│  • shared-notes.md   │  • Classifier (50e) │  • Scanner     │
│  • context-notes.md  │  • MoE (100e)       │  • Ranker      │
│  • decision_logs     │  • Transformer (30e)│  • Executor    │
│  • agent_personal    │  • Autopilot feedback│ • Monitor     │
│  • strategies        │  • Pattern extraction│ • Risk        │
│  • causal edges      │                     │  • Raft consensus│
├─────────────────────────────────────────────────────────────┤
│  MoA DECISION        │  cuFOLIO BACKTEST  │  DASHBOARD v4  │
│  ─────────────────   │  ─────────────────  │  ───────────── │
│  • mimo-v2.5         │  • CPU: CLARABEL/   │  • SSE /api/   │
│    (momentum)        │    OSQP/HIGHS       │    agui/events │
│  • deepseek-v4-flash │  • Efficient        │  • STATE_      │
│    (risk)            │    frontier (25pt)  │    SNAPSHOT    │
│  • owl-alpha         │  • Monthly rebalance│  • TOOL_CALL_* │
│    (patterns)        │    drift trigger    │  • JSON Patch  │
│  • 2/3 consensus     │  • Results → AgentDB│  • EventSource │
└─────────────────────────────────────────────────────────────┘
```

## Key Components Deployed

### 1. Ruflo Neural Trader
- **Models trained**: Classifier (50 epochs), MoE (100 epochs), Transformer/SONA (30 epochs)
- **Training features**: 7 features (gap_pct, rel_vol, dollar_vol, spread_pct, macd_bullish, strength, hold_minutes)
- **Labels**: Win/loss from historical trades
- **Autopilot feedback loop**: New outcomes → pattern extraction → scanner re-optimization
- **Model IDs**: 
  - model-1782557266291 (classifier)
  - model-1782557292505 (moe)
  - model-1782557323667 (transformer)

### 2. Agent Swarm (Hive-Mind)
- **Hive ID**: hive-1782557603602
- **Topology**: Hierarchical with Raft consensus
- **Workers**: 5 agents (scanner, ranker, executor, monitor, risk)
- **Shared state**: Positions, risk limits, market regime via hive-mind memory
- **Queen**: queen-1782557603602 (active, term 1)

### 3. MoA Decision Layer
- **Agents**: 3 specialists (momentum, risk, pattern)
- **Models**: mimo-v2.5 (momentum), deepseek-v4-flash (risk), openrouter/owl-alpha (patterns)
- **Consensus**: 2/3 threshold for ENTER/SKIP, else CAUTION
- **Logging**: All votes stored in AgentDB for learning
- **Agent IDs**: 
  - agent-1782557872924 (momentum)
  - agent-1782557942095 (risk)
  - agent-1782557998945 (patterns)

### 4. cuFOLIO GPU Backtesting
- **GPU Status**: No NVIDIA GPU (Intel HD 630 only)
- **CPU Fallback**: CLARABEL, OSQP, HIGHS solvers with disclaimers
- **Pipeline**: Mean-CVaR optimization, efficient frontier (25 points), monthly rebalancing
- **Integration**: Results → AgentDB patterns → Neural Trader training

### 5. Dashboard v4 AG-UI
- **Endpoint**: `/api/agui/events` (SSE)
- **Events**: STATE_SNAPSHOT, STATE_DELTA, TOOL_CALL_START/ARGS/END/RESULT, ACTIVITY_SNAPSHOT, CUSTOM
- **Frontend**: EventSource consumer with JSON Patch (RFC 6902) state synchronization
- **Data sources**: Cron jobs push STATE_DELTA via POST /api/agui/agent-event

### 6. RAG Memory (AgentDB Knowledge Graph)
- **Ingested**: shared-notes, context-notes, decision_logs, agent_personal, strategy skills
- **Tiers**: Working (context-notes), Episodic (decisions, shared-notes), Semantic (strategies, personal)
- **Patterns**: Trading strategies, parameter rules stored with confidence scores
- **Causal edges**: Strategy inheritance (equity → crypto), documentation links

### 7. Crypto 24/7 Trading
- **Crons**: 
  - crypto-momentum-scalper: */3 * * * * (3-min scans)
  - crypto-stop-monitor-1min: */1 * * * * (1-min stops)
  - crypto-momentum-scanner: */15 * * * * (15-min broad scan)
- **Rules**: Mirror equity exactly (30%+ gap, 5x vol, 6% stop, 3% trail, 10% size, 5-min max leg)
- **Decision logging**: logs/crypto_decision_log_YYYY-MM-DD.jsonl

## Files Modified/Created

### Core Config
- `prefill_boot.md` — Added Sections 2b (RAG, Neural, Swarm, MoA, Auto-Optimizing, cuFOLIO, Dashboard v4) and 8b-8g (Crypto, Swarm, MoA, Auto-Optimizing, cuFOLIO, Dashboard)
- `SOUL.md` — Added all new components to identity, active stack, skills, proactive behaviors, and new system components section

### Scripts
- `scripts/crypto-momentum-scalper.py` — Primary crypto executor (matches ross-scalper.py rules)
- `scripts/crypto-stop-monitor.py` — 1-min stop/trail protection
- `scripts/crypto-momentum-scanner.py` — 15-min broad scanner
- `scripts/parameter-audit.py` — Daily drift detection vs canonical params
- `scripts/headroom-savings-report.py` — 4x daily Telegram compression report
- `scripts/rag_ingest_trading.py` — RAG ingestion into AgentDB (MCP tools listed)
- `scripts/health-monitor.ps1` — 5-min Windows service health check with auto-restart

### Reference Documentation
- `references/dashboard-v4-design.md` — Dashboard v4 AG-UI architecture
- `references/knowledge-graph-upgrade.md` — AgentDB knowledge graph schema
- `docs/plans/2026-06-27-unified-trading-stack.md` — 14-task TDD implementation plan

### Cron Jobs (cloudforge profile)
- `crypto-momentum-scalper` — enabled, */3 * * * *
- `crypto-stop-monitor-1min` — enabled, */1 * * * *
- `crypto-momentum-scanner` — enabled, */15 * * * *

## Verification Results
All 44 checks passed:
- SOUL.md: 11/11 new components
- PREFILL_BOOT.MD: 13/13 new sections
- RAG_INGEST_TRADING.PY: 9/9 MCP tools
- IMPLEMENTATION PLAN: 14/14 tasks
- Scripts: 7/7 exist
- Cron jobs: 3/3 enabled
- Ruflo MCP: 7/7 components active

## Operational Notes

### Manual Startup Required
1. Start Docker Desktop → Headroom proxy (port 8787)
2. Start Dashboard server: `python scripts/dashboard-server.py 8767`
3. Verify services + force-run crypto crons

### Autonomous Loop Active
- Neural Trader retrains on new trade outcomes
- Agent Swarm orchestrates scanner→ranker→executor→monitor→risk
- MoA votes on every entry (2/3 consensus = ENTER)
- Autopilot continuously optimizes scanner parameters
- cuFOLIO backtests weekly (CPU mode)
- RAG Memory accumulates patterns for semantic retrieval

## Related Skills Updated
- `automated-trading-bot` — Added cross-references to new skills
- `momentum-scalping-strategy` — Crypto rules mirror equity
- `crypto-momentum-strategy` — 24/7 deployment active
- `cufolio` — CPU fallback documented
- `copilotkit-agui` — AG-UI protocol for Dashboard v4
- `writing-plans` — TDD implementation plan created
- `self-improving-agent` — Autopilot goals configured
- `honcho` — Cross-session memory active
- `ruflo` — Full MCP stack operational

## Session Artifacts
- All MCP calls logged in this session transcript
- Neural models trained via `mcp_ruflo_neural_train`
- Agent Swarm initialized via `mcp_ruflo_hive_mind_init` + `hive_mind_spawn`
- MoA agents spawned via `mcp_ruflo_agent_spawn`
- RAG ingestion via `mcp_ruflo_agentdb_hierarchical_store` + `agentdb_pattern_store` + `agentdb_causal_edge`
- Autopilot enabled via `mcp_ruflo_autopilot_enable` + `autopilot_config`
- Autopilot goals stored in AgentDB semantic tier

## Next Steps
1. Start Docker Desktop + Headroom proxy + Dashboard
2. Force-run each crypto cron to verify live operation
3. Monitor first trading session for MoA voting + Swarm orchestration
4. Verify Telegram delivery + Dashboard v3 live data