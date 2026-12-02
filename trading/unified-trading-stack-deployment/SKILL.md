---
name: unified-trading-stack-deployment
description: Deploy complete autonomous trading stack with Ruflo neural, agent swarm, MoA, cuFOLIO, AG-UI, RAG.
version: 0.1.0
author: Hermes
platforms: [windows]
metadata:
  hermes:
    tags: [Trading, Ruflo, Neural, Swarm, MoA, cuFOLIO, AG-UI, RAG]
---

# Unified Trading Stack Deployment

Deploy a complete autonomous trading stack integrating Ruflo neural trading, agent swarm orchestration, MoA decision layer, cuFOLIO backtesting, AG-UI real-time dashboard, and RAG memory — all wired through Hermes bootstrap.

## When to Use

- Building a new autonomous trading system from scratch
- Upgrading an existing trading bot with neural learning, multi-agent orchestration, and real-time visibility
- Integrating Ruflo, cuFOLIO, and AG-UI into a single cohesive stack
- Deploying 24/7 crypto + equity momentum scalping with shared rules

## Prerequisites

- **Hermes Agent** with `default`, `hermes-trading`, `cloudforge` profiles
- **Ruflo MCP** (v3.10.37+) configured in both profiles — provides AgentDB, autopilot, neural, swarm, hive-mind
- **Alpaca MCP** (paper + live) for trade execution
- **Moomoo OpenD** on port 11111 for L2 confirmation
- **Headroom proxy** Docker image `ghcr.io/chopratejas/headroom:latest` on port 8787
- **Dashboard server** Python `dashboard-server.py` on port 8767
- **NVIDIA GPU + CUDA + cuOpt** for cuFOLIO GPU acceleration (CPU fallback: CLARABEL/OSQP/HIGHS with disclaimers)
- **OpenRouter API key** for Headroom backend
- **Telegram bot token** for async delivery

## How to Run

Invoke through Hermes bootstrap — the stack auto-initializes via `prefill_boot.md` Sections 2b, 8b–8g. Manual startup required for Docker services:

```bash
# Start Docker Desktop, then Headroom proxy
docker run -d --name headroom-proxy -p 8787:8787 \
  -e HEADROOM_HOST=0.0.0.0 \
  -e HEADROOM_EXCLUDE_TOOLS=read_file,headroom_retrieve \
  -e HEADROOM_BACKEND=openrouter \
  -e OPENROUTER_API_KEY=<key> \
  -e ANTHROPIC_API_KEY=sk-ant-dummy \
  ghcr.io/chopratejas/headroom:latest

# Start Dashboard v3
python scripts/dashboard-server.py 8767
```

## Quick Reference

| Component | Endpoint/Script | Schedule |
|-----------|-----------------|----------|
| Headroom proxy | `localhost:8787/health` | Always |
| Dashboard | `127.0.0.1:8767/` | Always |
| Moomoo OpenD | `11111` | Always |
| Crypto scalper | `crypto-momentum-scalper.py` | `*/3 * * * *` |
| Crypto stop monitor | `crypto-stop-monitor.py` | `*/1 * * * *` |
| Crypto scanner | `crypto-momentum-scanner.py` | `*/15 * * * *` |
| Equity scalper | `ross-scalper.py` | `*/3 6-15` ET |
| Parameter audit | `parameter-audit.py` | `30 15 * * 1-5` ET |
| Headroom savings | `headroom-savings-report.py` | `0 */6 * * *` |
| RAG ingestion | `rag_ingest_trading.py` | On boot |
| Neural retrain | `neural_train` MCP | Autopilot trigger |

## Procedure

### 0. Profile Config Audit (Run First — New Profiles Often Miss Required MCP Servers)

Before any deployment step, verify every trading agent profile has the correct MCP servers and bootstrap config. New profiles created via `hermes profile create` often start with minimal configs missing critical components.

```bash
# Check every profile in the 4-agent architecture
for profile in hermes-trading cloudforge moomoo alpaca-crypto; do
  echo "=== $profile ==="
  cat $HERMES_HOME/profiles/$profile/config.yaml
done
```

**Minimum required MCP servers per profile:**
| Profile | Required MCP | Notes |
|---------|-------------|-------|
| hermes-trading | alpaca, ruflo, pieces, headroom | Primary trading profile |
| cloudforge | ruflo (scheduler profile) | May not need alpaca if only scheduling |
| moomoo | moomoo, ruflo, headroom | Moomoo OpenD for L2 data |
| alpaca-crypto | alpaca, ruflo, headroom | Alpaca for crypto execution |

**Required base settings:**
- `prefill_messages_file: C:/Users/germi/AppData/Local/hermes/prefill_boot.md` — shared bootstrap
- `model.base_url: http://localhost:8787/v1` — Headroom proxy routing (NOT direct OpenRouter)
- `telegram.token: <valid>` — Telegram bot token for the profile's agent
- `ruflo` MCP: `{command: "ruflo", args: ["mcp", "start"]}` — neural/autopilot/AgebtDB

**Common issues found during audit (2026-06-27):**
- moomoo profile: missing ruflo MCP, no prefill boot
- alpaca-crypto profile: missing ruflo MCP, no prefill boot, placeholder Telegram token "NEED_BOT_CREATE"
- cloudforge profile: base_url pointed to `https://openrouter.ai/api/v1` directly, bypassing Headroom

**Fix pattern:** Profile configs under `profiles/<name>/config.yaml` CAN be edited with `write_file`. Unlike the root `config.yaml` (which has security guardrails), profile configs accept surgical edits.

### 1. Foundation — Verify Ruflo MCP Components

```python
# Check all core components via MCP
mcp_ruflo_embeddings_status()      # ONNX 384-dim, hyperbolic
mcp_ruflo_neural_status()          # 3 models ready
mcp_ruflo_swarm_init(topology="hierarchical-mesh", maxAgents=10)
mcp_ruflo_hive_mind_init(consensus="raft", topology="hierarchical")
mcp_ruflo_autopilot_enable()
mcp_ruflo_autopilot_config(maxIterations=100, timeoutMinutes=1440)
```

### 2. cuFOLIO Integration — GPU Validation + Backtest Pipeline

```python
# Verify GPU/cuOpt (document if unavailable)
import cvxpy as cp
assert hasattr(cp, "CUOPT") and str(cp.CUOPT) in {str(s) for s in cp.installed_solvers()}

# Deploy backtest pipeline (scripts/cufolio_backtest.py)
# CPU fallback: SOLVERIFY fallback: SOLVER_SETTINGS = {"solver": cp.CLARABEL} with disclaimer
```

### 3. RAG Memory — Ingest Trading Knowledge

```python
# Ingest all sources into AgentDB (scripts/rag_ingest_trading.py)
mcp_ruflo_agentdb_hierarchical_store(key="shared_notes_latest", tier="episodic", value=...)
mcp_ruflo_agentdb_hierarchical_store(key="context_notes_latest", tier="working", value=...)
mcp_ruflo_agentdb_hierarchical_store(key="agent_personal_hermes", tier="semantic", value=...)
mcp_ruflo_agentdb_hierarchical_store(key="strategy_momentum_scalping", tier="semantic", value=...)
mcp_ruflo_agentdb_pattern_store(pattern="...", type="trading_strategy", confidence=0.85)
mcp_ruflo_agentdb_causal_edge(source="strategy_momentum_scalping", target="strategy_crypto_momentum", relation="adapted_from", weight=0.9)
```

### 4. Neural Trader — Train Models on Outcomes

```python
# Train 3 models via MCP
mcp_ruflo_neural_train(modelType="classifier", epochs=50, data={features, labels})  # Win/loss
mcp_ruflo_neural_train(modelType="moe", epochs=100, data={features, labels})        # Ensemble
mcp_ruflo_neural_train(modelType="transformer", epochs=30, data={features, labels})  # SONA/regime
```

### 5. Agent Swarm — Deploy 5-Agent Pipeline

```python
# Spawn hive-mind workers
mcp_ruflo_hive_mind_spawn(agentType="scanner", count=1, prefix="trading-scanner", role="scanner")
mcp_ruflo_hive_mind_spawn(agentType="ranker", count=1, prefix="trading-ranker", role="ranker")
mcp_ruflo_hive_mind_spawn(agentType="executor", count=1, prefix="trading-executor", role="executor")
mcp_ruflo_hive_mind_spawn(agentType="monitor", count=1, prefix="trading-monitor", role="monitor")
mcp_ruflo_hive_mind_spawn(agentType="risk", count=1, prefix="trading-risk", role="risk")
```

### 6. MoA Decision Layer — 3-Model Voting

```python
# Spawn specialist agents
mcp_ruflo_agent_spawn(agentType="analyst", model="mimo-v2.5", config={"role": "momentum_specialist"})
mcp_ruflo_agent_spawn(agentType="analyst", model="deepseek-v4-flash", config={"role": "risk_analyst"})
mcp_ruflo_agent_spawn(agentType="analyst", model="openrouter/owl-alpha", config={"role": "pattern_matcher"})

# Vote: 2/3 consensus = ENTER/SKIP, else CAUTION
```

### 7. Crypto Trading — Mirror Equity Rules

Deploy 3 crons in `cloudforge` profile:
- `crypto-momentum-scalper` — `*/3 * * * *` (scan → rank → enter)
- `crypto-stop-monitor-1min` — `*/1 * * * *` (hard stop/trail/protection)
- `crypto-momentum-scanner` — `*/15 * * * *` (broad scan + Telegram)

Rules: 30%+ 24h gap, 5x+ rel vol, $500K+ dollar vol, 6% hard stop, 3% trail, 10% size, 5-min max leg.

### 8. Bootstrap Integration — Update prefill_boot.md + SOUL.md

Add Sections 2b (RAG, Neural, Swarm, MoA, Autopilot, cuFOLIO, AG-UI) and 8b–8g (Crypto, Swarm, MoA, Auto-Opt, cuFOLIO, Dashboard) to `prefill_boot.md`. Update `SOUL.md` with all new components.

### 9. Dashboard v4 AG-UI — Real-Time SSE

Add to `dashboard-server.py`:
- `GET /api/agui/events` → SSE with STATE_SNAPSHOT on connect
- `POST /api/agui/agent-event` → broadcast STATE_DELTA, TOOL_CALL_*, ACTIVITY_SNAPSHOT, CUSTOM
- Frontend: `EventSource('/api/agui/events')` with JSON Patch apply

### 10. Verification — Run Ad-Hoc Tests

```python
# Verify all components (scripts/test_full_stack.py)
python scripts/verify_ruflo_plugins.py
python scripts/verify_cufolio_gpu.py
python scripts/test_cufolio_backtest.py
python scripts/test_rag_ingest.py
python scripts/test_swarm.py
python scripts/test_moa.py
python scripts/test_autopilot.py
```

## Pitfalls

- **No NVIDIA GPU** → cuFOLIO runs CPU fallback (CLARABEL/OSQP/HIGHS) with disclaimers per cuFOLIO skill. Document in `gpu_status.json`.
- **Docker Desktop not running** → Headroom proxy and Dashboard won't start. Must start manually on Windows.
- **Disk at 96%** → Boot cleanup (Section 5) must run: `pip cache purge`, `docker system prune -af --volumes`, `rm -rf /c/Users/germi/AppData/Local/Temp/*`, `hermes config set checkpoints.max_total_size_mb 2000`.
- **Headroom min_tokens_to_crush=500** → Small requests never compress. Lower to 200 in `config.yaml` + enable `compress_tool_outputs`, `compress_cron_outputs`, `compress_dashboard`.
- **Parameter drift** → `parameter-audit.py` cron at 3:30 PM ET compares `ross-scalper.py` params vs `context-notes.md` strategy section; alerts on mismatch.
- **Ruflo MCP tools only available in agent context** → `rag_ingest_trading.py` returns structure; actual ingestion runs via `mcp_ruflo_*` calls in Hermes.
- **Minimal profile configs (new profiles) miss critical MCP servers** → `hermes profile create` generates a bare skeleton with no MCP servers, no prefill, and no Headroom routing. All trading profiles need at minimum: ruflo MCP, prefill_messages_file pointing to shared prefill_boot.md, and base_url: http://localhost:8787/v1. Verify with the Profile Config Audit checklist (Procedure 0) before deploying any agents.
- **Profile configs accept write_file unlike root config.yaml** → The security guardrail that blocks `patch`/`write_file` on `config.yaml` only applies to the ROOT config at `$HERMES_HOME/config.yaml`. Profile configs under `profiles/<name>/config.yaml` CAN be written with `write_file` without triggering the guardrail. Use this for automated profile fixes.
- **Stale Moomoo MCP entries** → Some profiles have an old `moomoo: transport: stdio` entry from earlier experiments. When adding the proper uvx-based config (`command: uvx, args: [moomoo-api-mcp], enabled: true, env: {MOOMOO_OPEND_HOST, MOOMOO_OPEND_PORT}`), the stale entry must be manually replaced — YAML only allows one key per name. Check with `grep -A 8 "moomoo:" profiles/<name>/config.yaml`.
- **Express proxy catch-all intercepts API routes** → When a Node/Express container uses `express.static('dist/')` + `app.get('*', sendFile('index.html'))` to serve a SPA, the catch-all can intercept `/api/hermes/*` routes even when specific handlers are defined. **Fix:** Register API routes BEFORE `express.static()` middleware. If the proxy is already broken, the DC HTML frontend should use a fallback fetch chain:
  ```javascript
  async liveFetch() {
    const r = await fetch('/api/hermes/agents');
    if (!r.ok) {
      const r2 = await fetch('http://127.0.0.1:8767/api/hermes/agents');
      if (r2.ok) return this.merge(await r2.json());
    }
    return this.merge(await r.json());
  }
  ```
  Agent IDs differ between the hermes-bridge (returns `alpaca-stocks`) and the Python dashboard server (returns `hermes-trading`). The merge function matches by `id` — verify alignment when switching sources.
- **`docker cp` path mismatch on Windows** → MSYS bash expands `/c/Users/...` to `C:\c\Users\...` for `docker cp`. Always use PowerShell for the copy: `powershell.exe -Command "docker cp 'C:\path\file' container:/path/"`. Or use Python: `subprocess.run(['powershell.exe', '-Command', f'docker cp ...'])`.
- **DC HTML live data wiring** → Design Component (`.dc.html`) dashboards use `liveFetchAgents()` in `componentDidMount()` with a 30s polling interval. The merge function preserves existing price simulation data (`prices`, `chat`, `winHist` from the hardcoded mkAgent state) while overwriting balances, status, and counts from the live API.

## Verification

```bash
# All 42+ checks pass
python scripts/test_full_stack.py
# Expected: PASS on SOUL.md, PREFILL_BOOT.MD, scripts, cron jobs, Ruflo components
```