# Mature Ruflo Deployment — Full Tool Utilization State

Captured 2026-06-27 from a live v3.14.2 deployment with all subsystems engaged.

## Sequence (Verified, Run Order)

### 1. Daemon Start & Config
```bash
/c/Users/germi/AppData/Roaming/npm/ruflo daemon start
```
Verify: `cat ~/.claude-flow/daemon.pid` → live PID; `cat ~/.claude-flow/daemon-state.json` → `"running": true`
Workers: map(15m), audit(10m), optimize(15m), consolidate(30m), testgaps(20m), predict, document

### 2. Autopilot Setup
```mermaid
mcp_ruflo_autopilot_config(maxIterations=500, timeoutMinutes=1440, taskSources=["team-tasks","swarm-tasks","file-checklist"])
mcp_ruflo_autopilot_enable()
```
Store goals via memory_store(namespace="autopilot"):
- `autopilot:goal:trading-monitor` — 15-min account checks during market hours
- `autopilot:goal:hermes-self-scan` — 6-hour bug/upgrade/stale-file scan

### 3. Embedding + Neural Init
```mermaid
mcp_ruflo_embeddings_init(model="Xenova/all-MiniLM-L6-v2")  # already done if initializedAt is set
mcp_ruflo_embeddings_neural(action="init")                    # enables SONA, flash attention, EWC++
mcp_ruflo_hooks_intelligence(mode="full")                     # shows all subsystems active
```
Returns: ruvector enabled with semanticDrift, memoryPhysics, stateMachine, swarmCoordination, coherenceMonitor.

### 4. Pattern Store Seeding
Read existing JSON (e.g. `learned_patterns.json`), iterate patterns, store each:
```mermaid
for each pattern in JSON:
  mcp_ruflo_agentdb_pattern_store(
    pattern=description_string,
    type="trading-pattern"|"trading-setup"|"anti_pattern",
    confidence=0.4..1.0
  )
```
Fallback: When ReasoningBank controller is disabled, patterns go to memory_store in `pattern` namespace.
Verify with: `mcp_ruflo_memory_search(namespace="pattern", query="...")` — returns 0.71-0.80 similarity.

### 5. Hive-Mind Init
```mermaid
mcp_ruflo_hive_mind_init(topology="hierarchical", consensus="raft", queenId="hermes")
mcp_ruflo_hive_mind_spawn(count=3, prefix="trading-worker", role="worker", agentType="worker")
```
Picks up existing swarms: if the agent registry already has scanner/ranker/executor/monitor/risk agents, they auto-join as workers. Total workers = existing + spawned.

### 6. ReasoningBank Enablement
Edit `~/.claude-flow/config.yaml` to add:
```yaml
controllers:
  reasoningBank:
    enabled: true
    level: 2
    mode: bm25-semantic-hybrid
  vectorBackend:
    enabled: true
    level: 2
  hierarchicalMemory:
    enabled: true
    level: 1
  tieredCache:
    enabled: true
    level: 1
  memoryGraph:
    enabled: true
    level: 2
  memoryConsolidation:
    enabled: true
    level: 3
```
Then: `cd ~ && ruflo daemon stop && ruflo daemon start`
Controller state activates on next MCP server init (new Hermes session). Until then, memory_store fallback handles pattern search.

### 7. Session Snapshot
Store a structured session summary via:
```mermaid
mcp_ruflo_memory_store(
  key="trading:session:YYYY-MM-DD",
  namespace="trading",
  value="complete session state summary text",
  upsert=true
)
```
This enables cross-session recall: "what was the state last session?" → `memory_search(namespace="trading")`.

### 8. Feedback Recording (Neural Learning Feed)
```mermaid
mcp_ruflo_agentdb_feedback(
  taskId="seed-patterns-YYYYMMDD",
  agent="hermes",
  success=true,
  quality=0.8
)
```

## Final State (Mature Deployment)

| Subsystem | Status | Details |
|-----------|--------|---------|
| Daemon | Running | 7+ workers, PID in daemon.pid |
| Autopilot | Enabled | 500 iterations, 2 stored goals |
| Embeddings | Initialized | 384-dim, hyperbolic, L2 |
| Neural Substrate | ON | SONA + flash attention + EWC++ |
| Pattern Store | Seeded | 14+ patterns (hold_time, day_of_week, anti_pattern, scale_out) |
| Hive-Mind | Active | Hierarchical + Raft, 8 workers (5 existing + 3 spawned) |
| Session Memory | Stored | `trading:session:YYYY-MM-DD` with full state |
| ReasoningBank | Config set | BM25+semantic hybrid (activates on next session init) |
| Hybrid HNSW Search | Working | 0.71-0.80 similarity on trading pattern queries |

## No-Agent Monitoring Cron Pattern

For lightweight monitoring that doesn't consume LLM tokens per run:
1. Write a Python script that checks state, stores snapshot to `~/.claude-flow/data/`
2. Schedule via cronjob with `no_agent: true`, `script: "your-script.py"`
3. Script's stdout is saved but no LLM runs
4. Autopilot picks up the stored snapshots on next session

Example scripts:
- `trading-perf-monitor.py` — Alpaca account snapshot every 15 min
- `hermes-self-scan.py` — syntax/disk/orphan/server health checks every 6h

## Known Quirks
- `agentdb_controllers` reads from in-process MCP state, not config file — config only reflects on session init
- `agentdb_pattern_store` falls to `memory_store` in `pattern` namespace when ReasoningBank disabled (still works, just search via `memory_search` not `agentdb_pattern_search`)
- Daemon cwd matters on Windows: run `cd ~ && ruflo daemon start` not from project subdirectory
- `ruflo daemon status` is slow (loads ONNX model) — use `cat daemon-state.json` for quick check
- `agentic-flow: Not installed` doctor warning is a false negative for ruflo v3.14+ (bundled internally)
