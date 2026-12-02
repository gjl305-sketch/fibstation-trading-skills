# Ruflo MCP Tools → Trading Bot Application Map

Comprehensive mapping of every Ruflo MCP tool group to Hermes trading bot use cases.
Surveyed 2026-06-15 across a running v3.10.37 instance (daemon PID 10420, 5 workers, 100% success rate).

---

## Tier 1 — High Impact, Ready Now

### agentdb_pattern_store / agentdb_pattern_search

**What:** BM25+semantic hybrid pattern storage with HNSW index. Supports multi-field weighting, MMR diversity, cross-encoder rerank, type-penalty factor.

**Current gap:** ReasoningBank controller is disabled by default (requires daemon config change, not just MCP key store). 0 patterns stored. When disabled, `agentdb_pattern_store` falls back to memory_store — patterns ARE stored with embeddings and ARE searchable via `memory_search(namespace="pattern")`.

**Trading application:**
- Replace `learned_patterns.json` file-based storage with vector-indexed trade patterns
- Store: winning setup signatures (entry price, volume, float, catalyst, time-of-day, day-of-week)
- Query: "similar to CCTG setup" → get semantically-ranked past outcomes with confidence scores
- Hybrid mode means BM25 matches keywords + semantic matches meaning = best of both

**Setup:**
```bash
# Check controller status
# mcp_ruflo_agentdb_controllers
# Look for reasoningBank: enabled=true

# If disabled: patterns still work via memory_store fallback
# Verify fallback storage:
# mcp_ruflo_memory_search(namespace="pattern", query="test")
# Returns results via HNSW even without ReasoningBank

# To enable ReasoningBank: edit ~/.claude-flow/config.yaml then restart daemon
# (storing config keys via agentdb_hierarchical_store does NOT enable it)

# Store a trade pattern
# mcp_ruflo_agentdb_pattern_store(
#   pattern="low-float-gap-volume-spike: ENTC entry at 9:35 AM, +12% in 8min",
#   type="trading-setup",
#   confidence=0.85
# )

# Search similar setups
# mcp_ruflo_agentdb_pattern_search(
#   query="low float gap up volume spike momentum",
#   topK=5,
#   minConfidence=0.3
# )
```

### memory_store / memory_search

**What:** Key-value store with 384-dim ONNX vector embeddings. HNSW indexed. 5 namespaces present: system, trading-practice, telegram, trading, crypto-monitors.

**Current gap:** Only 1 entry in trading namespace. 100% embedding coverage (all 5 have vectors).

**Trading application:**
- Store daily market snapshots: gainers list, volume leaders, sector rotation, market regime
- Store scanner output at each run with vector embedding of the scan context
- Pre-session query: "find conditions like today" → recall similar historical market states
- Cross-reference with trade outcomes: "what worked last time conditions were like this"

**Example namespace structure:**
```
trading/market-snapshot-2026-06-15
trading/scanner-run-2026-06-15-0930
trading/winning-setup-ENTC
trading/losing-setup-SMTK
crypto-monitors/btc-regime-2026-06-15
```

### embeddings_search / embeddings_compare

**What:** Semantic similarity across stored data. Supports Euclidean or Poincaré (hyperbolic) geometry. HNSW search with RaBitQ quantized index option (32x compression).

**Trading application:**
- Encode current market conditions as a vector: [gap%, volume_ratio, float_size, relative_volume, premarket_change]
- Search for nearest-neighbor historical conditions
- Compare today's vector against winning-day clusters vs losing-day clusters
- Poincaré geometry may better capture hierarchical market structure (sectors, regimes)

---

## Tier 2 — Medium Impact, Light Setup

### workflow_create / workflow_execute

**What:** Define multi-step workflow DAGs with step types: task, condition, parallel, loop, wait. Variables, step output binding, pause/resume, retry policy.

**Trading application — "trading-session" workflow:**
```
Step 1: Scanner (parallel) → run stock-gapper + crypto-mover + options scanners
Step 2: Consolidator → rank by score, filter duplicates, apply MACD filter
Step 3: Pattern matcher → query agentdb_pattern_search for each candidate
Step 4: Decision → buy/skip/pass with confidence score + rationale
Step 5: Executor → place orders via Alpaca MCP
Step 6: Monitor → start stop-loss watches, log to memory_store
Step 7: Reporter → format and send to Telegram
```

**Benefits vs cron-only:** Workflow persists across sessions. Each step is tracked, retryable, auditable. Can pause mid-session and resume.

### task_create / task_assign / task_complete

**What:** Persistent task management with agent assignment, dependency tracking, priority, tags, type.

**Trading application:**
- Create a "review scanner output" task at each cron tick
- Assign to a trading agent for analysis
- Track completion and store result in memory
- List tasks across sessions for retrospective

### coordination_orchestrate

**What:** Multi-agent coordination with parallel, sequential, pipeline, or broadcast strategy.

**Trading application:**
- Parallel fan-out: scanner agents run simultaneously (stocks / crypto / options)
- Pipeline: scanner → analyzer → executor → reporter, each stage waits for the previous
- Broadcast: notify all agents of market regime change

### neural_train / neural_predict

**What:** Train SONA/MoE/EWC models on task outcomes. <1ms adaptation cycles. Pattern capacity configurable.

**Current gap:** 0 models trained. 0 patterns in neural store.

**Trading application:**
- Feed 28+ historical trade outcomes (from trade_outcomes.json) as training data
- Features: entry time, gap%, volume ratio, float size, day-of-week, catalyst type
- Labels: win/loss, P&L, hold time
- Query model before each trade for success probability score
- Over time, model learns which setups work for THIS user in THIS market regime

---

## Tier 3 — Future / Lower Impact

### swarm_init / swarm_health / swarm_shutdown

**What:** Multi-agent topology (hierarchical, mesh, hierarchical-mesh, star, hybrid). Consensus (raft, byzantine, gossip, quorum). Max 50 agents.

**State:** 1 swarm was created (hierarchical-mesh, 5 agents) but terminated.

**Trading application:**
- Scanner agent (monitors gappers continuously)
- Analyzer agent (runs pattern matching, technical filters)
- Risk agent (checks portfolio exposure, position sizing)
- Executor agent (places orders with safety checks)
- Monitor agent (tracks open positions, stop-losses)
- Agents vote on entry via consensus protocol

### hive_mind_*

**What:** Queen-led collective intelligence. Broadcast, consensus, shared memory. Byzantine-FT support.

**Trading application:**
- Queen agent coordinates specialist workers: stock-trader, crypto-trader, options-trader
- Shared memory holds portfolio state, risk limits, open orders
- Broadcast market regime changes to all workers
- Consensus on major decisions (portfolio rebalance, strategy switch)

### aidefence_scan / aidefence_has_pii

**What:** Prompt injection, jailbreak, PII detection. <10ms latency.

**Trading application:**
- Pre-flight check before sending scanner output to Telegram — strip API keys, tokens
- Sanitize user-provided trading parameters before passing to Alpaca MCP
- Scan news/article content for prompt injection before feeding to trading LLM

### analyze_diff_*

**What:** Git diff analysis with LLM-graded change classification, risk scoring, reviewer suggestions.

**Trading application:**
- Analyze scanner script changes before deploying new patterns
- Risk-score trading strategy modifications
- Auto-classify changes as "scanner-config" vs "execution-logic" vs "reporting"

---

## System State Reference (from 2026-06-15 audit)

| Component | Status | Detail |
|-----------|--------|--------|
| Ruflo version | v3.10.37 | Latest: v3.10.46 (patch gap, non-critical) |
| Daemon | RUNNING | PID 10420, 5 workers, 667 runs, 100% success |
| Memory DB | 0.20 MB | sql.js + HNSW, 5 entries, 100% embedding coverage |
| Embeddings | all-MiniLM-L6-v2 | 384-dim, SIMD, hyperbolic Poincaré support |
| AgentDB controllers | 4/6 active | ReasoningBank disabled, VectorBackend disabled |
| Neural models | 0 trained | 0 patterns, 0 accuracy history |
| TypeScript | v6.0.3 | Installed globally |
| agentic-flow | v2.0.13 | Bundled inside ruflo; doctor false negative |
| Swarm | terminated | Was hierarchical-mesh, 5 agents, specialized strategy |
| System health | 100/100 | All checks passed |

## Autopilot + Daemon Deployment for Continuous Trading Optimization (2026-06-18)

**Pattern:** Deploy Ruflo daemon with autopilot enabled, storing persistent cross-session goals in AgentDB hierarchical memory (semantic tier). The daemon's 5 workers (map, audit, optimize, consolidate, testgaps) feed the autopilot's task sources continuously.

**Setup (via MCP):**
```bash
# 1. Start daemon (if not running)
/c/Users/germi/AppData/Roaming/npm/ruflo daemon start

# 2. Configure autopilot
# mcp_ruflo_autopilot_config(maxIterations=100, timeoutMinutes=1440, taskSources=["swarm-tasks","file-checklist","team-tasks"])
# mcp_ruflo_autopilot_enable()

# 3. Store persistent goals in AgentDB semantic tier
# mcp_ruflo_agentdb_hierarchical_store(key="autopilot:goal:trading-performance", tier="semantic", value="...")
# mcp_ruflo_agentdb_hierarchical_store(key="autopilot:goal:hermes-self-improvement", tier="semantic", value="...")

# 4. Register patterns for retrieval
# mcp_ruflo_agentdb_pattern_store(pattern="...", type="trading-optimization", confidence=0.9)
# mcp_ruflo_agentdb_pattern_store(pattern="...", type="agent-maintenance", confidence=0.9)
```

**Two goals deployed in this session:**

| Goal | Scope | Frequency | Deliverables |
|------|-------|-----------|--------------|
| **Trading Performance Optimization** | 3 accounts: Stock Gapper (PA3KYCQ9AO80), Crypto (BTC/ETH/SOL/ADA/LINK/MATIC/UNI/AAVE), QQQ/TQQQ/SQQQ Options | Param tuning: every 4h; Deep optimization: daily 4PM ET | Telegram updates on param changes |
| **Hermes Self-Improvement Scan** | All profiles (default, hermes-trading, cloudforge), skills, cron, config.yaml, scripts, dashboard, gateway, MCP, Honcho, Pieces OS | Light scan: every 2h; Deep audit: daily 2AM CT | shared-notes.md findings, critical → Telegram, auto-patched skills |

**Key findings:**
- Goals persist across sessions in AgentDB hierarchical memory (semantic tier)
- Daemon workers provide background intelligence: map(15m), audit(10m), optimize(15m), consolidate(30m), testgaps(20m)
- Pattern storage falls back to `memory_store` in `pattern` namespace when ReasoningBank controller is disabled — verified working via `memory_search(namespace="pattern")`
- Autopilot picks up from stored goals on next session start

---

## Recommended Implementation Order

1. **Enable ReasoningBank** — requires editing `~/.claude-flow/config.yaml` + daemon restart. Not toggleable via MCP alone. Without it, patterns still work via memory_store fallback: search `memory_search(namespace="pattern")` instead of agentdb_pattern_search
2. **Migrate existing trade data** — copy trade_outcomes.json and learned_patterns.json into agentdb_pattern_store (falls to memory_store; verify with memory_search)
3. **Start memory-indexing scanner output** — add a cron wrapper that calls memory_store after each scanner run
4. **Build the pre-market workflow** — parallel scanners → pattern match → decision
5. **Deploy Autopilot + Daemon for continuous optimization** — see section above for complete pattern
6. **Train neural model** — feed 28 historical trades once enough outcomes accumulate
7. **Set up aidefence guard** — Telegram pre-flight PII scan
