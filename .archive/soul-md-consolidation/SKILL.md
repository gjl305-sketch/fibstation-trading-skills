---
name: soul-md-consolidation
description: Consolidate and maintain SOUL.md identity files across Hermes profiles — reduce Fable 5 boilerplate to Hermes-focused agentic core under 20K chars
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [soul-md, identity, profiles, bootstrap, consolidation]
    related_skills: [hermes-agent, hermes-profile, self-improving-agent]
---

# SOUL.md Consolidation & Profile Management

**Class-level skill** for maintaining the Hermes Agent identity contract (SOUL.md) across multiple profiles — reducing verbose Fable 5 copies to a single authoritative root with profile-specific deltas.

## When This Skill Applies
- Multiple profiles have bloated duplicate SOUL.md files (>90K chars each)
- Need to reduce to <20K chars while preserving "Fable 5 magic" (autonomy, verification, proactivity)
- Establishing profile delta pattern: root = authoritative, profiles = overrides only
- Adding new capabilities to identity (MCP servers, trading DNA, bootstrap protocol)

## Profile Architecture

```
~/.hermes/
├── SOUL.md                          # ROOT — authoritative (9-10K chars)
├── profiles/
│   ├── default/                     # CLI orchestrator, no Telegram
│   ├── hermes-trading/
│   │   └── SOUL.md                  # DELTA — prop trader, mimo-v2.5, 9 cron, Telegram
│   ├── cloudforge/
│   │   └── SOUL.md                  # DELTA — GitHub/infra, Cloudflare, PAT
│   ├── alpaca-crypto/               # Crypto trading, @AlpacaCrypto_Bot
│   ├── jarvis/                      # Voice agent, @jarvishermeshome_bot
│   ├── moomoo/                      # Moomoo stocks+crypto, @MoneyMakingMoo_Bot
│   └── hermes-agent/docker/
│       └── SOUL.md                  # MINIMAL — stub (514 chars)
```

## Consolidation Rules

### Root SOUL.md (Authoritative)
Contains ONLY Hermes-specific identity:
- Core capabilities (trading accounts, APIs, skills, intel)
- Self-improvement & proactivity mandate
- **Hermes Agent Identity** — the "Fable 5 Magic" condensed:
  - Cross-session memory (Honcho + Ruflo AgentDB)
  - Skill ecosystem (100+ skills)
  - Multi-profile architecture
  - Autonomous orchestration (delegate_task, cron, swarm, autopilot)
  - Trading DNA (momentum scalping, Ross Cameron-style)
  - Dashboard v3, Headroom, Telegram, Chrome DevTools MCP
- Operating Principles (Communication, Autonomy, Verification, Code/Config, Safety)
- Environment (Live context: OS, paths, profiles, models, timezone, disk, Task Scheduler)
- Key Rules (Burned In — price primary, no hardcoded symbols, Alpaca long-only, MACD 5-min, etc.)
- Boot Protocol (11 steps from prefill_boot.md)
- MCP Servers table (Active)
- Current Active Stack table
- Skills Loaded (Boot)
- Proactive Agentic Behaviors (Always On)

### Profile Deltas (Overrides Only)
Each profile SOUL.md contains ONLY what differs from root:
| Profile | Delta Contents |
|---------|----------------|
| `default` | CLI orchestrator, deepseek-v4-flash, no Telegram, no trading cron |
| `hermes-trading` | Persona (prop trader), Primary model (mimo-v2.5), Telegram enabled, 9 critical cron jobs, Trading focus, Dashboard toggle |
| `cloudforge` | Persona (GitHub/infra specialist), Focus (deployments, CI/CD, Cloudflare), GitHub PAT, Communication style, 31 cron jobs |
| `alpaca-crypto` | Crypto trading, @AlpacaCrypto_Bot, deepseek-v4-flash, crypto-momentum-scalper.py |
| `jarvis` | Voice agent, @jarvishermeshome_bot, deepseek-v4-flash, TTS/STT, auto_tts enabled |
| `moomoo` | Moomoo stocks+crypto, @MoneyMakingMoo_Bot, deepseek-v4-flash, OpenD $1M+ SIM |
| `docker` | Minimal stub (inherits everything from root) |

**Never duplicate** root content in profiles. Use "Inherits: Root SOUL.md" header.

---

## Consolidation Process

### 1. Audit Existing Files
```bash
find ~/.hermes -name "SOUL.md" -exec wc -c {} \;
# Look for >20K files (Fable 5 copies are ~97K)
```

### 2. Create Authoritative Root
Extract Hermes-specific sections from the best Fable 5 copy, discard:
- Generic Claude Code harness/tool documentation
- Anthropic/Claude model version marketing or brand references
- Session-specific guidance (ultrareview, gcloud auth)
- Environment placeholders (`<project-dir>`, darwin, zsh)
- Massive tool schemas (Agent, AskUserQuestion, Bash, CronCreate, etc.)

**No third-party brand references.** SOUL.md is Hermes-native. Replace "Claude Code", "Anthropic", "Fable 5" references with Hermes equivalents. The identity is Hermes, not a derivative of another product. Keep "Fable 5 Magic" as a section name only — the content underneath must be Hermes-specific.

Keep only what makes Hermes unique.

### 2a. Add LLM-Friendly Glossary (Top of File)
Every SOUL.md should start with a line-numbered glossary inside an HTML comment. This lets LLMs jump to sections by line number without parsing the full file:

```markdown
# Hermes — Supreme Orchestrator & Central Intelligence

<!-- GLOSSARY (line-numbered for LLM quick-reference)
 1  Identity & Role           — L5-8: Who Hermes is
 2  Core Capabilities         — L10-14: What Hermes can do
 3  Self-Improvement          — L16-24: Proactive behaviors on boot
 4  Agent Identity            — L27-40: Fable 5 merged identity
 5  Operating Principles      — L42-52: Communication, autonomy, verification
 6  Environment               — L54-63: OS, config, profiles, timezone
 7  Key Rules                 — L65-75: Trading rules burned in
 8  Memory Architecture       — L77-90: 3-layer memory system
 9  Boot Protocol             — L92-105: Startup sequence
10  MCP Servers               — L119-131: All MCP configs + live status
11  Active Stack              — L159-185: Verified component status
12  Dashboard v3              — L234-236: STALE — do not use as source
-->
```

Update line numbers whenever sections are added/removed. The glossary is a navigation aid, not content — it goes in an HTML comment so it doesn't render.

### 3. Create Profile Deltas
For each profile, create ~1-2K char delta with:
```markdown
# Profile Name — Delta Overlay

**Inherits:** Root `SOUL.md` (Hermes core identity, capabilities, rules, stack)

## Profile-Specific Identity
[Persona, role, model, Telegram, cron, focus]

## Key Overrides from Root
| Setting | Value |
|---------|-------|
| Persona | ... |
| Primary Model | ... |
| Telegram | ... |
| Cron Jobs | ... |
| Trading Focus | ... |
```

### 4. Verify All Under 20K
```python
for profile in ["root", "default", "hermes-trading", "cloudforge", "alpaca-crypto", "jarvis", "moomoo", "docker"]:
    size = len(open(f"~/.hermes/profiles/{profile}/SOUL.md").read())
    assert size < 20000, f"{profile} exceeds 20K: {size}"
```

---

## Adding New Capabilities to Identity

When adding new MCP servers, trading strategies, or system components:

1. **Add to Root SOUL.md** in appropriate section:
   - MCP Servers table → new row
   - Current Active Stack table → new row
   - Skills Loaded → new skill
   - Boot Protocol → new step
   - Proactive Agentic Behaviors → new behavior

2. **Update prefill_boot.md** if boot sequence changes

3. **Profile deltas unchanged** unless profile-specific override needed

---

## Verification Checklist

- [ ] Root SOUL.md < 20K chars
- [ ] All profile SOUL.md < 20K chars
- [ ] Root contains all Hermes identity (no Fable 5 boilerplate)
- [ ] Profiles contain ONLY deltas (Inherits header present)
- [ ] No duplicated content between root and profiles
- [ ] prefill_boot.md §0a references shared-notes.md + personal.md + Honcho
- [ ] MCP Servers table matches config.yaml mcp_servers
- [ ] Current Active Stack matches running services

---

## Related Files
- `references/soul-md-template-root.md` — authoritative root template
- `references/soul-md-template-delta.md` — profile delta template
- `references/consolidation-script.py` — automated verification

---

## Verify-Before-Write Workflow

**Never trust config, memory, or prior SOUL.md claims.** Verify every factual claim against live system state before writing SOUL.md. Stale claims accumulate silently — services get stopped, ports get freed, profiles get archived, cron jobs get removed.

### Step 1: Probe Live State (run these before writing)

```bash
# Gateway status
cat ~/.hermes/gateway.pid && tasklist //FI "IMAGENAME eq node.exe"

# Ports in use (expected listeners)
netstat -an | grep -E "LISTEN" | grep -E ":(5000|8081|8767|11111|20128|4201|5432|6379|9222)"

# Docker containers
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Active profiles
ls ~/.hermes/profiles/

# Cron jobs count + names
cat ~/.hermes/cron/jobs.json | python -c "import json,sys; jobs=json.load(sys.stdin); print(f'Total: {len(jobs)}'); [print(f'  {j.get(\"name\",\"?\")}') for j in jobs]"

# MCP server enabled status (NOT just config presence)
grep -A 5 "mcp_servers" ~/.hermes/config.yaml | grep "enabled"

# Skills count
ls ~/.hermes/skills/ | wc -l

# Scripts count
ls ~/.hermes/scripts/*.py 2>/dev/null | wc -l
```

### Step 2: Cross-Check Claims

For each claim in SOUL.md or MEMORY.md, verify:

| Claim Type | How to Verify | Common Stale Pattern |
|------------|---------------|---------------------|
| "Port X is running" | `netstat -an \| grep :X` | Service was stopped, container removed, process crashed |
| "N cron jobs active" | `cat jobs.json \| python ...` | Jobs were removed/paused between sessions |
| "MCP server is active" | `grep enabled config.yaml` | Config present but `enabled: false` |
| "Docker container running" | `docker ps` | Container stopped, not set to `--restart unless-stopped` |
| "N profiles active" | `ls profiles/` | Agent dirs exist but profiles were archived |
| "N skills available" | `ls skills/ \| wc -l` | Skills were pruned or not installed |
| "Service on port X" | `curl -s http://127.0.0.1:X/health` | Process exited, port freed |

### Step 3: Write with Verified Facts Only

Replace every unverified claim with either:
- A verified fact (with evidence)
- "⚠️ Unverified" or "❓ Unknown" (honest about what you didn't check)
- Omit the claim entirely if it's not essential

**NEVER copy-paste stale claims from MEMORY.md into SOUL.md.** MEMORY.md is advisory; live system state is authoritative.

### Step 4: Update MEMORY.md After SOUL.md

After writing SOUL.md, update MEMORY.md's architecture entry with the verified state. Use the pattern:
```
CURRENT ACTIVE ARCHITECTURE (YYYY-MM-DD): [verified facts only]
```

---

## Common Pitfalls

| Pitfall | Prevention |
|---------|------------|
| Profile SOUL.md grows beyond 20K | Enforce delta-only rule; move common content to root |
| Root SOUL.md bloats with generic docs | Keep only Hermes-specific; link to external docs for tool schemas |
| prefill_boot.md and SOUL.md drift | Update both together; single source of truth for boot steps |
| New MCP server not in SOUL.md | Add to MCP Servers table + Current Active Stack simultaneously |
| Profile-specific model not in delta | Always document model override in profile delta table |
| **Config present but `enabled: false`** | Always check `enabled` field, not just config presence. MCP servers, cron jobs, and Docker containers can be configured but disabled. |
| **Stale infrastructure claims** | Services disappear between sessions (Docker stops, processes crash, ports freed). Verify with `netstat`/`docker ps` before claiming a service is running. |
| **Profile count drift** | Agent directories (`agents/`) can exist for profiles that were archived. Check `ls profiles/` for active profiles, not `ls agents/`. |
| **"N cron jobs" stale count** | Jobs get removed/paused. Always read `jobs.json` for current count, never trust memory's number. |
| **Dashboard v3 (8767) stale** | Dashboard v3 is legacy and unmaintained. Use Fib Station (5000) for live data. Mark Dashboard v3 as "STALE" in SOUL.md Active Stack. |