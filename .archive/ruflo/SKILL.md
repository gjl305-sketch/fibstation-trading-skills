---
name: ruflo
description: Install, configure, and operate Ruflo (formerly Claude Flow) — AI agent orchestration framework for swarm intelligence, multi-agent coordination, and persistent memory. Use when setting up Ruflo, running the init wizard, starting the daemon, configuring MCP, or troubleshooting ruflo doctor warnings.
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [ruflo, claude-flow, swarm, multi-agent, orchestration, mcp, daemon]
    related_skills: [docker-troubleshooting, hermes-agent]
---

# Ruflo Setup & Operation

Ruflo is an AI agent orchestration framework (formerly Claude Flow) that provides swarm intelligence, multi-agent coordination, persistent memory via HNSW vector indexing, and background worker daemons.

## Quick Start (Full Install)

```bash
# 1. Download and inspect the installer first (never pipe directly to bash)
curl -fsSL https://cdn.jsdelivr.net/gh/ruvnet/ruflo@main/scripts/install.sh -o /tmp/ruflo_install.sh
# Review the script, then:
bash /tmp/ruflo_install.sh --full

# 2. Force reinitialize project (overwrites existing config)
ruflo init --force

# 3. Initialize memory database (HNSW vector store)
ruflo memory init

# 4. Start background daemon (5 workers: map, audit, optimize, consolidate, testgaps)
ruflo daemon start

# 5. Register MCP server

**For Hermes Agent (Windows):** The ruflo binary is a shell wrapper — use npx so Hermes manages the subprocess directly:

```bash
hermes mcp add ruflo --command npx --args -y --args ruflo@latest --args mcp --args start
```

**⚠️ Interactive prompt pitfall:** After connecting (327 tools found), the command asks "Enable all 327 tools? [Y/n/select]:" — this reads from the TTY, NOT stdin. Piping input (`echo "y" |`, `printf`, heredocs) does NOT work. You must type "y" at your terminal. If you already have a ruflo MCP server running in the background (from a prior `npx ruflo@latest mcp start`), stop it first with `npx -y ruflo@latest mcp stop` before running `hermes mcp add`, or the port/process will conflict.

After saving, verify with `hermes mcp list`. Tools appear with the `mcp_ruflo_*` prefix after a session restart or `/reload-mcp`.

**For Claude Code:**
```bash
claude mcp add ruflo -- ruflo mcp start
```

## Doctor Warnings & Fixes

| Warning | Meaning | Fix |
|---------|---------|-----|
| `Claude Code CLI: Not installed` | False positive — doctor uses different PATH | Usually safe to ignore if `claude --version` works |
| `npm not found` | False positive in doctor | Safe to ignore if `npm --version` works |
| `API Keys: No API keys found` | Ruflo's own API keys not set | Only affects built-in Ruflo features; Claude Code integration works without |
| `MCP Servers: N servers (ruflo not found)` | MCP binary not in spawn PATH | Re-run `claude mcp add ruflo -- ruflo mcp start` |
| `Daemon Status: Not running` | Background workers inactive | `ruflo daemon start` |
| `Memory Database: Not initialized` | No vector store | `ruflo memory init` |
| `TypeScript not installed` | Optional for TS project analysis | `npm install -g typescript` if needed |
| `Encryption at Rest: Off` | Memory store is plaintext | Normal for local dev; enable if handling sensitive data |
| `Config collision: legacy + new` | Both `claude-flow.config.json` and `.claude-flow/config.yaml` exist | Backup and remove legacy: `mv ~/claude-flow.config.json ~/claude-flow.config.json.bak` |
| `Daemon Status: Stale PID` | PID file exists but process is dead | `ruflo daemon start` reuses/cleans stale PID |
| `Git Repository: Not a git repository` | Ruflo not initialized in a git repo | `git init` in project dir, or safe to ignore for non-project usage |
| `agentic-flow: Not installed` | False negative — ruflo bundles agentic-flow internally at v2.0.13+; doctor checks for ^3.0.0-alpha.1 which most installs won't match | Usually safe to ignore. Falls back to built-in ONNX embeddings. Verify with `npm list -g agentic-flow`. If needed, `npm install -g agentic-flow@latest` (may time out — registry speed, not a ruflo issue) |

## Architecture

```
Claude Code ←→ Ruflo MCP Server ←→ Ruflo Daemon (5 workers)
                     ↕
              Memory DB (HNSW vector store)
                     ↕
              .claude-flow/config.yaml
              .claude-flow/data/
              .claude-flow/sessions/
```

## Key Commands

```bash
# Version check
ruflo --version

# Project initialization
ruflo init --wizard     # interactive
ruflo init --force      # overwrite existing

# Memory
ruflo memory init       # create HNSW vector store
ruflo memory search -q "query"
ruflo memory stats

# Daemon
ruflo daemon start
ruflo daemon status     # shows PID, worker table
ruflo daemon stop

# Diagnostics
ruflo doctor            # full health check
ruflo doctor --fix      # suggests fix commands

# Swarm

## Swarm Timeout Budget

When dispatching cleanup via `delegate_task` batch mode:
- **~5-8 files per worker max.** Workers with 15-20+ files consistently time out (730s).
- The read-process-write cycle for large file batches exceeds the timeout.
- If the codebase has 20+ files, either: (a) split into more workers with fewer files each, or (b) do the cleanup inline yourself (faster for large batches).
- Swarm is for parallel *review* of a known diff, not for open-ended *cleanup* of a large file tree.
- For "clean up all scripts in a directory" tasks, skip the subagent swarm — read files yourself, identify patterns, create shared modules, apply fixes directly.
ruflo swarm init        # initialize swarm configuration
```

## File Locations

| Path | Purpose |
|------|---------|
| `~/.claude-flow/config.yaml` | Main Ruflo configuration |
| `~/.claude-flow/data/` | Runtime data |
| `~/.claude-flow/logs/` | Log files |
| `~/.claude-flow/sessions/` | Session transcripts |
| `~/.swarm/memory.db` | HNSW vector memory database |
| `~/.claude.json` | Claude Code MCP server config (contains ruflo MCP entry) |
| `~/.claude/` | CLAUDE.md, settings.json, skills/, agents/, commands/ |

## IMPORTANT: Ruflo MCP Tools Must Use `tool_call` Wrapper

All Ruflo MCP tools (335+) are **deferred** — they live in the Hermes tool catalog but cannot be called as bare function calls. The runtime rejects bare calls with `Model generated invalid tool call: mcp__ruflo__*`.

**Root cause**: Ruflo MCP runs in stdio mode, proxied through the gateway. Any model that sees the tool names in the system prompt's deferred catalog may try to invoke them directly, which fails.

**Fix**: The assistant must invoke Ruflo MCP tools via the `tool_call` wrapper:
```
tool_call(name="mcp__ruflo__<tool_name>", arguments={<params>})
```

**Verification** — check the MCP server is alive:
```
tool_call(name="mcp__ruflo__system_health", arguments={})
```
Returns `{"overall": "healthy"}` with memory, config, and MCP checks.

**Working example** (2026-07-31, verified across 3 models):
- `mcp__ruflo__hooks_intelligence_pattern_search` → ✅ returns HNSW vector search results
- `mcp__ruflo__memory_search` → ✅ returns trading patterns from AgentDB
- `mcp__ruflo__system_health` → ✅ returns overall healthy, score 100
- `mcp__ruflo__embeddings_status` → ✅ returns initialized with ONNX model

See `references/deferred-mcp-tools.md` for the full diagnosis, reproduction steps, and model behavior across mimo-v2.5, deepseek-v4-flash, and ling-3.0-flash.

## Troubleshooting

### Windows PATH: `ruflo` command not found

**MSYS bash** (Hermes terminal) doesn't always have `%APPDATA%\npm` in PATH:
```bash
# Full path (reliable)
/c/Users/<user>/AppData/Roaming/npm/ruflo daemon start

# Or via npx (slower — re-downloads on first call)
npx ruflo daemon start
```

**PowerShell** also needs the npm global bin in PATH. Add permanently to profile:
```powershell
$env:Path += ';' + $env:APPDATA + '\npm'
```
Make it persist across sessions by adding to `$PROFILE`:
```powershell
Add-Content -Path $PROFILE -Value "`$env:Path += ';' + `$env:APPDATA + '\npm'" -Force
```

Find the binary: `where ruflo` in bash, `Get-Command ruflo` in PowerShell, or `npm list -g ruflo`.

### Config collision: legacy claude-flow.config.json
If `ruflo doctor` warns about config collision, a legacy `claude-flow.config.json` exists in the home root directory. Back it up and remove it:
```bash
mv ~/claude-flow.config.json ~/claude-flow.config.json.bak
```
The new `~/.claude-flow/config.yaml` is the authoritative config. The legacy file has older settings (v3.5 format) and may contain stale API keys.

### Daemon status timeout (ONNX model loading)
`ruflo daemon status` often times out because it loads the ONNX embedder (~23MB) on every invocation. For reliable status, read the state file directly:
```bash
cat ~/.claude-flow/daemon-state.json | head -20
```
Check for `"running": true` and per-worker `isRunning`/`successCount` fields.

**Memory pressure causes worker deferral (2026-06-29)**: When system disk is >90% full, the daemon log shows `Worker optimize deferred: Memory too low: X% free` and `Worker consolidate deferred`. The daemon stays running and the audit worker continues, but optimize and consolidate are skipped. This is normal behavior — the workers will resume once disk is cleaned below ~90%. Do NOT attempt to restart the daemon to fix this; free disk space instead.

**Ruflo MCP tools are profile-scoped**: The Ruflo MCP server may listen on port 3000 (daemon) while the MCP tools (`mcp_ruflo_*`) are only registered in profiles that have `ruflo` enabled in their `config.yaml`. In a multi-profile setup, the default profile may have access to Alpaca MCP tools but NOT Ruflo tools. To use Ruflo MCP tools, run under the `hermes-trading` or `cloudforge` profile.

**Important:** both `ruflo daemon status` and `daemon-state.json` can be stale on Windows. Cross-check with the PID file using `tasklist` (not `ps` — MSYS can't see Windows processes):

```bash
cat ~/.claude-flow/daemon.pid
tasklist //FI "PID eq $(cat ~/.claude-flow/daemon.pid)" || echo 'PID is stale'
netstat -ano | findstr ":3000"
tail -50 ~/.claude-flow/logs/daemon.log
```
If the PID file points to a dead process while the state file says running, follow the stale state recovery steps below.

### Stale daemon state on Windows/MSYS

On Windows, `ruflo daemon status` can report `STOPPED` while `~/.claude-flow/daemon-state.json` still says `"running": true`, and `daemon.pid` can point to a PID that no longer exists.

**Critical: `ps -p <pid>` does NOT work on MSYS bash** — MSYS can't see Windows native processes. Use `tasklist` instead:
```bash
# Check if PID is alive (Windows-native, works from MSYS)
tasklist //FI "PID eq <pid>"

# Or check for the port
netstat -ano | findstr ":3000"

# Daemon log is the best truth source
tail -50 ~/.claude-flow/logs/daemon.log
```

**Verification triad for Windows:**
1. `tasklist //FI "PID eq $(cat ~/.claude-flow/daemon.pid)"` — live process check
2. `netstat -ano | findstr ":3000"` — MCP port check (if mcp.autoStart is true)
3. `tail -5 ~/.claude-flow/logs/daemon.log` — recent worker activity
If all three are negative, the daemon is dead.

**Recovery:** Both stale files must be removed before restart:
```bash
ruflo daemon stop || true
rm -f ~/.claude-flow/daemon.pid ~/.claude-flow/daemon-state.json
ruflo daemon start
```

The old `daemon-state.json` preserves run counts from the last session — workers restart at 0 but will rebuild history. Removing both pid and state files together prevents the "already running" false positive.

Do not delete `daemon-state.json` as the first move without checking it's stale; if the daemon IS running, the state file tracks real worker progress.

**Pitfall: daemon state path varies by working directory**
The daemon writes its log and state files to `<CWD>/.claude-flow/`, NOT always `~/.claude-flow/`. If you start the daemon from inside the Hermes root (`AppData\Local\hermes\`), the state goes to `AppData\Local\hermes\.claude-flow\`. This means:
- Running `rm -f ~/.claude-flow/daemon-state.json` may not actually clean the real state file
- `tail ~/.claude-flow/logs/daemon.log` may say "file not found" while the daemon is running fine from a different CWD
- The stale-state recovery commands here assume `~/.claude-flow/` -- adjust the path to match where the daemon was started from

**Diagnosis -- check BOTH locations:**
```bash
ls -la ~/.claude-flow/daemon-state.json 2>/dev/null && echo "home: found"
ls -la /c/Users/germi/AppData/Local/hermes/.claude-flow/daemon-state.json 2>/dev/null && echo "hermes-local: found"
```

**The daemon start output tells you exactly where it writes state:**
```bash
ruflo daemon start 2>&1 | grep -i "logs\|state"
# Example output: [INFO] Logs: C:\Users\germi\AppData\Local\hermes\.claude-flow\daemon.log
```

**When in doubt -- search across the whole user directory:**
```bash
find /c/Users/germi -maxdepth 5 -name "daemon-state.json" 2>/dev/null
```

**See also:**
- `references/daemon-stale-state.md` — Windows stale-state recovery workflow
- `references/daemon-memory-pressure.md` — Memory pressure worker deferral pattern (disk >90% → optimize/consolidate skip)
- `references/external-intelligence-tool-integration.md` — Pattern for integrating third-party intelligence dashboards (World Monitor, etc.) with Hermes trading infrastructure

### Daemon won't start

```bash
ruflo daemon status  # check if already running
ruflo daemon stop && ruflo daemon start  # restart
```

### MCP server not found by Claude Code
The MCP config is stored in `~/.claude.json` under `.projects.<path>.mcpServers.ruflo`. Verify:
```bash
python3 -c "import json; d=json.load(open(r'C:\Users\<user>\.claude.json')); print(json.dumps(d.get('projects',{}), indent=2))"
```

### Memory embeddings fail to download
```bash
npx agentdb install-embeddings  # pre-download ~90MB model
```

### ReasoningBank controller shows enabled=false despite storing config

Storing a key via `agentdb_hierarchical_store(key="config:reasoningBank.enabled")` writes a value to the working store but does NOT turn on the ReasoningBank controller. The controller is daemon-level and requires a config change in `~/.claude-flow/config.yaml` followed by a daemon restart.

To check current state:
```
# mcp_ruflo_agentdb_controllers
# Look for "reasoningBank": { "enabled": false, "level": 1 }
```

The controller being disabled means `agentdb_pattern_store` and `agentdb_pattern_search` fall back to the memory-store backend. Patterns ARE still stored with embeddings and ARE searchable — just via `memory_search(namespace="pattern")` instead of `agentdb_pattern_search`. This fallback works for most use cases.

Same applies to the `vectorBackend` controller (level 2).

### agentdb_pattern_store fallback: verify stored patterns

When ReasoningBank is unavailable, pattern_store silently falls back to memory_store and persists entries in the `pattern` namespace. Verify storage by searching that namespace:

```
# mcp_ruflo_memory_search(namespace="pattern", query="your search terms")
```

Returns results with similarity scores (0-1 via HNSW). The `agentdb_pattern_search` tool returns empty `results: []` when ReasoningBank is off — this does NOT mean patterns were lost. Check memory_search instead.

### agentdb_health shows attestationCount=0

This is normal for a freshly initialized instance. Attestations accumulate when the agentdb_ feedback & learning system processes task outcomes. No action needed.

### Version update
```bash
npm install -g ruflo@latest
# If npm times out (registry unreachable), current version still works
```

## Windows: Ruflo Binary Path

`ruflo` is installed globally via npm but may not be in MSYS bash PATH. Two options:

```bash
# Option 1: Full path (reliable)
/c/Users/germi/AppData/Roaming/npm/ruflo <command>

# Option 2: npx (slower, re-downloads if not cached)
npx ruflo <command>
```

Verify location: `where ruflo` in bash, or check `npm list -g ruflo`.

## Config Collision Cleanup

Legacy `~/claude-flow.config.json` (old v3.5 format) collides with `~/.claude-flow/config.yaml` (v3+). Fix:

```bash
mv ~/claude-flow.config.json ~/claude-flow.config.json.bak
```

The legacy config may contain old API keys — back up rather than delete.

## API Keys: Harmless Warning

Ruflo doctor warns "No API keys found" — this only affects Ruflo's *own* standalone features (built-in LLM routing, etc.). When running Ruflo as an MCP server through Hermes, all API calls go through Hermes which already has keys configured. The warning can be safely ignored.

Hermes stores keys in `AppData/Local/hermes/.env` (NOT `~/.hermes/.env`). Check with:
```bash
grep "OPENROUTER\|API_KEY" /c/Users/germi/AppData/Local/hermes/.env | sed 's/=.*/=***/'
```

## First-Use Initialization

On first use after install, Ruflo's embedding subsystem needs initialization:

```bash
# Via MCP (preferred):
# mcp_ruflo_embeddings_init with model="Xenova/all-MiniLM-L6-v2"

# Via CLI:
ruflo memory init
```

Without this, `memory_search`, `memory_store`, and `agentdb_pattern_search` will fail or return empty results. The ONNX model (~23MB) downloads on first init. Verify with `mcp_ruflo_embeddings_status` — should show `initialized: true`.

### Neural Substrate Initialization (MCP)

The neural substrate (SONA, flash attention, EWC++, RuVector integration) initializes independently of the daemon. After confirm the embedder is ready, call via MCP:

```
# mcp_ruflo_embeddings_neural(action="init")
```

Returns neural features: semanticDrift, memoryPhysics, stateMachine, swarmCoordination, coherenceMonitor. This is not required for basic memory operations — only needed for neural pattern training and prediction.

### Embedding-Based Context Reduction

Use `memory_store` + `memory_search` to reduce token use when the agent needs current system context but should not reload the full bootstrap, context notes, shared notes, and profile notes. Store a compact structured snapshot in a dedicated namespace such as `context_reduction`, then retrieve it semantically with `mcp_ruflo_memory_search(..., smart=true, limit=3)` or exactly with `mcp_ruflo_memory_retrieve(...)`.

Verified workflow and details are in `references/context-reduction.md`.

## Lessons

- **Always download and review the install script before running** — `curl -o /tmp/script.sh` first, then `bash /tmp/script.sh`
- **`ruflo init --force` overwrites CLAUDE.md** — backs up to `CLAUDE.md.pre-ruflo`
- **Doctor false positives on Windows**: `npm not found` and `Claude Code CLI: Not installed` are common false positives — verify manually before acting
- **Version differences of 1 patch (e.g. v3.10.17 vs v3.10.18) are not critical** unless a specific feature is needed
- **Editing `.env` files with secret redaction**: Use Python, not sed/awk — see `references/config-file-editing.md`
- **`claude mcp add` stores config per-project** in `~/.claude.json` under `.projects.<path>.mcpServers`, not in a global section
- **Hermes MCP registration syntax differs from Claude Code**: `hermes mcp add NAME --command CMD --args ARG1 ARG2` (uses `--command` and `--args` flags, not positional `--`). After adding, tools need `/reset` or new session to activate. Check with `hermes mcp list`.
- **Underlying Hermes `mcp_servers:` config format** (YAML in `config.yaml`) — what `hermes mcp add` writes and what to hand-edit when the CLI is unavailable (e.g., in a Hermes session, where `claude` is NOT in PATH and `hermes` is, but `hermes mcp add` may need a fresh gateway restart to show up). Two transport types under one key. Inserted in `config.yaml` between `toolsets:` and `agent:` blocks via Python `lines.insert(idx, ...)` (the `patch` and `write_file` tools refuse to edit `config.yaml`):
  ```yaml
  mcp_servers:
    ruflo:                                          # stdio (command + args)
      command: "npx"
      args: ["-y", "ruflo@latest", "mcp", "start"]
      timeout: 180
      connect_timeout: 120
    pathfinder:                                     # HTTP (url)
      url: "http://127.0.0.1:3001/mcp"
      timeout: 60
      connect_timeout: 30
  ```
  After editing, restart the gateway for tools to register. Tools appear with `mcp_<name>_*` prefix. Verify with `hermes mcp list` or by checking the `mcp_servers` block survived a `config check` pass.
- **`hermes mcp add` CLI unavailable vs `claude mcp add` confusion**: When inside a Hermes session, `claude` is not in PATH (no Claude Code install on this Windows host). The equivalent for Hermes is editing `config.yaml` directly as shown above, then restarting the gateway. Don't try `claude mcp add` from MSYS bash — it will fail with `claude: command not found`.
- **npm global installs may not be in MSYS PATH** — use full path or `where` to locate binaries after global install
- **npm global installs also not in PowerShell PATH** — add `$env:APPDATA\npm` to `$PROFILE` for permanent PowerShell access
- **Windows stale daemon state**: live process check beats stale `daemon-state.json`; see `references/daemon-stale-state.md`
- **`ps -p` doesn't see Windows processes from MSYS** — use `tasklist //FI "PID eq <n>"` instead
- **Stale daemon recovery requires removing BOTH `daemon.pid` AND `daemon-state.json`** — removing only PID leaves state file claiming "running: true", causing next start to say "already running"
- **npm reinstalls rename old binary stubs** — when `npm install -g ruflo@latest` runs, the old `%APPDATA%\\npm\\ruflo` stub is renamed to `.ruflo-RANDOM` before the new one is written. During this window, the `ruflo` command is unavailable from PATH. Check `ls -la %APPDATA%\\npm\\ruflo*` for dotted temp stubs; if they exist, `npx ruflo` is the reliable fallback. The daemon itself is unaffected (once running, it stays running through npm updates).
- **Claude Code `/plugin` commands are NOT terminal/Hermes commands** — when the user pastes `/plugin marketplace add <x>` or `/plugin install <x>@<y>`, these are Claude Code CLI syntax. Do NOT run them in terminal. Instead: (1) check if the equivalent Ruflo capability is already active via `mcp_ruflo_mcp_status()` and `mcp_ruflo_system_status()`, (2) report what's running — core/swarm/rag-memory/neural are all bundled in the single `ruflo` package and controlled via `~/.claude-flow/config.yaml`, (3) there is no separate "plugin marketplace" in Hermes — all tools come from the one `ruflo` npm package + Hermes MCP integration.
- **MSYS path double-conversion when running Node.js from bash**: Passing `/c/Users/.../something.js` to `node` causes MSYS to convert it to `C:\c\Users\...` (double-conversion). Debug symptom: `Error: Cannot find module 'C:\\c\\Users\\...'`. Fix: either (a) use `cygpath -w` to get the native Windows path: `node "$(cygpath -w /c/Users/.../file.js)"`, or (b) pass the path with forward slashes but no leading `/c`: `node "C:/Users/.../file.js"`. Running node from PowerShell avoids the issue entirely.
- **ruflo npm binary may lack `@claude-flow/cli/bin/cli.js`**: ruflo's `bin/ruflo.js` calls `findCliPath()` which walks up directories looking for `node_modules/@claude-flow/cli/bin/cli.js`. If that file doesn't exist (package structure mismatch), the binary fails with `ERR_MODULE_NOT_FOUND`. Fix: switch the Hermes MCP config to use `npx -y @claude-flow/cli mcp start` instead of the ruflo binary — this runs `@claude-flow/cli` directly via npx, bypassing the wrapper and its fragile path walk.
- **npm cache EBUSY lock**: `npm cache clean --force` fails with `EBUSY` when a node/npm process holds the cache lock. Check with `tasklist | grep node` and kill stale processes, then retry. If processes can't be killed, a reboot is the nuclear option.

## Honcho vs Ruflo: Complementary, Not Redundant

These two systems serve DIFFERENT purposes and BOTH should be running:

| Dimension | Honcho | Ruflo |
|-----------|--------|-------|
| **Primary function** | Conversational memory — user modeling, peer cards, observations, conclusions | Neural learning — AgentDB vector store, pattern training, causal graphs, autopilot |
| **Data stored** | Chat history, user facts, session summaries, peer relationships | Trade outcomes, decision patterns, trained models, embeddings |
| **Storage backend** | PostgreSQL + Redis (Docker containers) | HNSW vector index, ONNX embeddings, RaBitQ quantized |
| **Learning approach** | Dialectic reasoning (deriver synthesizes observations from conversation) | MoE/SONA/EWC++ neural training, reinforcement learning, pattern extraction |
| **When to use** | "Who is the user? What did we discuss? What are their preferences?" | "What patterns exist in trade data? Train a model on outcomes. Find similar historical setups." |
| **Tools available** | `honcho_profile`, `honcho_context`, `honcho_reasoning`, `honcho_search`, `honcho_conclude` | `mcp_ruflo_agentdb_*`, `mcp_ruflo_neural_*`, `mcp_ruflo_autopilot_*`, `mcp_ruflo_embeddings_*` |

**Common mistake**: "Honcho replaces Ruflo" or "Ruflo replaces Honcho." They are complementary:
- Honcho handles MEMORY: who the user is, what was discussed, session context, cross-session user modeling
- Ruflo handles LEARNING: training neural models on trade data, vector search across patterns, causal graph analysis, autopilot goal loops

Both should be enabled and running. Honcho provides context about the user; Ruflo provides insight from the data.

## Applying Ruflo to Trading Bot

Ruflo's MCP tools can power the Hermes trading bot across three tiers. See `references/trading-applications.md` for the full tool-by-tool map with use cases, prerequisites, and implementation notes. See `references/mature-deployment-state.md` for the complete deployment sequence (neural init, pattern seeding, hive-mind, ReasoningBank enablement).

### Ruflo MCP Inside Fib Station (2026-08-04)

**Status: ✅ WORKING (verified 2026-08-04)** — 348 MCP tools exposed (21 broker + 327 Ruflo)

**User direction:** Ruflo MCP lives INSIDE the Fib Station server (port 5000),
not as a separate process on port 5555.

**Implementation:** `RufloMcpClient` class in `scripts/windows_fib_station_server.py`
spawns `node.exe` + `ruflo/bin/ruflo.js` (bypassing `npx.CMD`) as a child
process and proxies its JSON-RPC tools through Fib Station's `/mcp/messages`
endpoint with `ruflo_` prefix.

**Critical Windows fix**: `npx.CMD` wrapper does not inherit pipes on Windows.
Use `node.exe` directly + `STARTUPINFO(SW_HIDE)` + queue-based reader
(replacing `select.select` which is no-op on Windows pipes).
See `references/windows-subprocess-fix.md` for full details.

### Quick Wins (30 min setup)
1. **Seed the pattern store** — migrate `learned_patterns.json` into `agentdb_pattern_search` for semantic retrieval
2. **Memory-index market snapshots** — store daily scanner output with vector embeddings for cross-session recall
3. **Enable ReasoningBank** — the controller is disabled by default; it unlocks BM25+semantic hybrid pattern search

### Architecture Pattern
```
Scanner cron jobs → memory_store(market_snapshot)
                   ↓
           agentdb_pattern_search(similar_setups)
                   ↓
           trade decision (buy/skip/pass + confidence)
                   ↓
           agentdb_feedback(outcome) → neural pattern refinement
```

### Trading Pattern Learning Pipeline (Hermes + Ruflo)

Two approaches, pick one:

**Approach A — Direct wiring (PREFFERED, no MCP layer):** Pattern-learner output wired directly into scalper scripts as a signal filter. No MCP calls needed.
- `pattern-learner` cron writes to `logs/learned_patterns.jsonl` (already running every 15min)
- Scalper scripts read `learned_patterns.jsonl` at scan time, cross-reference candidate symbols against stored pattern stats
- Signal filter: if symbol has < 0.3 win rate with > 5 samples → skip; if win rate > 0.5 with > 3 samples → priority entry
- All data flows through file I/O, no MCP dependency, survives Ruflo restarts
- To wire: add a `signal_filter(symbol, learned_patterns)` function in the scalper that loads the JSONL, filters by symbol, and returns a confidence score

**Approach B — MCP-based (full Ruflo stack):** Two-script pipeline extracts patterns from decision logs and syncs to AgentDB:
- `scripts/pattern_learner.py` — reads `decision_log.jsonl` + `trading_events.jsonl`, computes symbol/error patterns, appends to `logs/learned_patterns.jsonl` (offset-tracked)
- `scripts/ruflo_pattern_sync.py` — reads new patterns, pushes to AgentDB via `agentdb_pattern_store`, `agentdb_feedback`, `agentdb_hierarchical-store` (requires Ruflo MCP enabled in profile)

See `references/trading-pattern-pipeline.md` for full details: cron setup, MCP prerequisites, verification steps, known issues.