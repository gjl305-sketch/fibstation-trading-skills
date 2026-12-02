---
name: hermes-bootstrap-maintenance
description: Maintain and evolve the Hermes Agent bootstrap protocol (prefill_boot.md) — loading sequence, skill orchestration, memory providers, MCP verification, self-improvement cycle
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [bootstrap, prefill-boot, initialization, self-improvement, memory, mcp]
    related_skills: [hermes-agent, self-improving-agent, soul-md-consolidation]
---

# Hermes Bootstrap Maintenance

**Class-level skill** for maintaining the `prefill_boot.md` bootstrap contract — the mandatory initialization sequence every Hermes session must complete before any work.

## When This Skill Applies
- Adding new initialization steps to boot (new MCP servers, memory providers, skills)
- Updating skill load order or adding profile-specific skills
- Evolving the self-improvement cycle requirements
- Adding cross-agent communication to boot (shared-notes, personal.md, Honcho)
- Verifying all required systems are healthy before reporting status

## Bootstrap Contract (prefill_boot.md §0)

**Mandatory sequence — every session, no exceptions:**

```
## 0. Bootstrap Confirmation — Mandatory Recap + User Prompt
After completing ALL sections below, output:
1. "✅ Bootstrap loaded" confirmation
2. Brief system recap: model in use, cron health (green/errors), Honcho status, gateway status, Pieces OS status
3. Line: "Disk: X% used"
4. Any detected issues or blockers
5. Then end with: "What would you like to work on?"

## 0a. Shared Notes — Cross-Agent Communication
Before anything else, sync with other agents:
- Read `shared-notes.md` — check for @your-agent-name messages and recent activity
- Read `agents/<your-agent-name>/personal.md` — your identity and current state
- Load skill: `shared-notes` — universal agent communication workflows
- Write a brief session summary to `shared-notes.md` after completing boot
```

## Section Map & Current Contents

| Section | Purpose | Key Actions |
|---------|---------|-------------|
| **1. Skills** | Load all boot skills via `skill_view(name)` | 11 core + profile-specific + MCP servers (Alpaca, Moomoo) |
| **2. Memory & Context** | Load cross-session context | Honcho peer card, Honcho context, session_search, skill patterns, cron verification |
| **2a. Pieces** | Code snippet memory | Verify Pieces OS (port 39300), health check, start if down |
| **3. Gateway Daemon** | Ensure Hermes gateway running | Check status, start if needed, Task Scheduler registration |
| **4. Background Services** | Launch dashboard, live data feed | Dashboard (5000), Fib Station bridge |
| **5. Context Notes** | Save local snapshot | `context-notes.md` with date, positions, cron, gateway, decisions |
| **6. Runtime** | Skills always available | Trading infrastructure, MACD/RSI, scanners, vision scanner, etc. |
| **7. Fractal Options** | Quick scan/backtest | QQQ impulse-retrace 67.4% WR |
| **8. Ross Scalper** | Aggressive momentum bot | ross-scalper.py + monitor + EOD, cron jobs |
| **9. Portfolio Reporting** | Daily learn report | ross-scalper-report.py, 4:30 PM ET, Telegram delivery |
| **10. Hard Rules** | Non-negotiable constraints | No hardcoded symbols, dynamic loading, verify outcomes, crypto excluded from limits |

---

## Adding a New Boot Step

When adding a new system (MCP server, memory provider, skill, background service):

1. **Determine section** — Memory (2/2a/2b/2c), Skills (1), Services (3/4), or Hard Rules (10)
2. **Add to prefill_boot.md** in correct section with:
   - Clear purpose statement
   - Verification command (curl, health check, skill load)
   - Start command if not running
   - Health criteria (what "healthy" looks like)
3. **Add to Skills Loaded (Boot)** list in SOUL.md
4. **Add to MCP Servers table** in SOUL.md if applicable
5. **Add to Current Active Stack** table in SOUL.md
6. **Update this skill's Section Map** table

### Multi-Profile Bootstrap Wiring

When a new skill/MCP/server must load across ALL profiles, DON'T edit just one `prefill_boot.md`:

1. Find all bootstraps: `find ~/.hermes -name 'prefill_boot.md'`
2. Known locations:
   - `~/.hermes/prefill_boot.md` (default profile)
   - `~/.hermes/shared/universal/prefill_boot.md` (shared contract, loaded by all profiles)
   - `~/.hermes/profiles/hermes-trading/prefill_boot.md`
   - `~/.hermes/profiles/cloudforge/prefill_boot.md`
3. For each, use the `patch` tool to add the new skill entry in its §1 Skills list
4. Placement convention: compression/output-improvement skills go first (caveman); trading skills go after `hermes-agent`; infrastructure skills join their peers
5. **CRITICAL: Also update ALL 7 agent personal.md files** — every cross-cutting skill needs a reference in each agent's identity doc. These files live under `~/.hermes/agents/<name>/personal.md`. The 7 agents: hermes, hermes-trading, cloudforge, jarvis, alpaca-crypto, moomoo-stocks, moomoo-crypto.
6. Verify every file was updated: `grep -n "<skill-name>" $(find ~/.hermes/agents -name "personal.md")` and `grep -n "<skill-name>" $(find ~/.hermes -name 'prefill_boot.md')`
7. Update the "Profile-Specific Boot Variations" table above if a profile has reason to skip
8. Log to Bootstrap Evolution History table below

Common pitfall: editing only the universal/shared bootstrap and forgetting the 3 standalone profile bootstraps. Each has its own self-contained §1 Skills list and must be patched individually.

**Double common pitfall**: updating prefill_boot.md files but forgetting the 7 agent personal.md files. The boot covers skill loading, but each agent personal.md is their identity doc and may have its own infrastructure references or boot instructions that mention (or omit) the skill.

### Example: Adding New MCP Server "example-mcp"

**In prefill_boot.md §1 Skills:**
```
- example-mcp MCP (configured) — description of what it provides
```

**In prefill_boot.md new §2d (or appropriate):**
```markdown
## 2d. Example MCP — Description
Example MCP provides X functionality — integrate it into every session:

**On Boot:**
1. Verify health: `curl -s http://localhost:health/health` → status=healthy
2. If not running: start command
3. Load skill: `example-mcp` — workflows
```

**In SOUL.md MCP Servers table:**
```
| **Example** | transport | Purpose |
```

**In SOUL.md Skills Loaded:**
```
..., `example-mcp`
```

**In SOUL.md Current Active Stack:**
```
| Example MCP | ✅ Connected | Details |
```

---

## Self-Improvement Cycle (Mandatory)

**Every boot must end with:**
1. System health scan (all sections above)
2. Identify issues/blockers
3. Proactive suggestions on: work/projects, news/opportunities, trading performance, system improvements, personal growth
4. Output the mandatory recap + "What would you like to work on?"

**Never skip.** This is the compounding mechanism.

---

## Profile-Specific Boot Variations

| Profile | Differences |
|---------|-------------|
| `default` | deepseek-v4-flash, CLI orchestrator, no Telegram bot, no trading cron |
| `hermes-trading` | mimo-v2.5, @Hermetrading_bot, Alpaca stock execution, Moomoo L2 confirm, ross-scalper.py |
| `cloudforge` | deepseek-v4-flash, @Hermesquantumnexusbot, 31 cron jobs (scheduler), no direct trading |
| `moomoo` | deepseek-v4-flash, @MoneyMakingMoo_Bot, Moomoo OpenD (stocks + crypto), $1M+ SIMULATE |
| `alpaca-crypto` | deepseek-v4-flash, @AlpacaCryptoBot (create via @BotFather), crypto-momentum-scalper.py |
| `jarvis` | deepseek-v4-flash, @jarvishermeshome_bot, voice assistant, no trading |

**Shared across all trading profiles:** prefill_boot.md, shared-notes.md, agents/<name>/personal.md, shared/scripts/, shared skills (all 15 trading skills referenced), Honcho, Ruflo

**Non-trading profiles (default, cloudforge):** Do NOT load trading skills on boot unless the task requires it.

---

## Verification Checklist (Run Every Boot)

- [ ] prefill_boot.md loaded
- [ ] shared-notes.md read + summary written
- [ ] personal.md read (own agent)
- [ ] Honcho peer card loaded (30+ facts)
- [ ] Ruflo initialized (embeddings, autopilot, AgentDB)
- [ ] All 11+ boot skills loaded
- [ ] Alpaca MCP connected (paper + live)
- [ ] Moomoo OpenD running (11111)
- [ ] mcp-time MCP connected (get_current_time, convert_time tools)
- [ ] Alpha Vantage MCP or Fib Station /api/hermes/alphavantage endpoint reachable
- [ ] CloakBrowser installed (stealth Chromium — pip show cloakbrowser)
- [ ] Chrome DevTools MCP available
- [ ] Pieces OS alive (port 39300)
- [ ] Gateway running (Task Scheduler)
- [ ] Hermes CLI shim correct shebang (`#!/usr/bin/env python`, not `python3`)
- [ ] Hermes CLI subcommand is `hermes cron list` (not `hermes cronjob list`)
- [ ] Dashboard responding (8767/8770)
- [ ] Cron jobs green (cronjob list)
- [ ] context-notes.md saved
- [ ] Mandatory recap output
- [ ] User prompt: "What would you like to work on?"
- [ ] **agents/ directory complete** — every profile has a matching `agents/<name>/personal.md`. Verify:
  ```bash
  find ~/.hermes/agents -name "personal.md" | sort
  ls ~/.hermes/profiles/
  ```
- **Cross-cutting skills consistent across all personal.md** — any skill listed in prefill_boot.md §1 that has agent-level implications (browser, caveman, etc.) must appear in ALL agent personal.md files. **Current state (2026-08-06)**: only 2 agents exist (`agents/hermes/personal.md`, `agents/hermes-trading/personal.md`). The "all 7" references are stale. Verify: `grep -rn "browser|caveman" ~/.hermes/agents/*/personal.md`

---

## Common Pitfalls

| Pitfall | Prevention |
|---------|------------|
| Skipping shared-notes/personal.md | §0a is mandatory — enforce before section 1 |
| Forgetting new MCP in boot | Add to §1 Skills AND appropriate §2 subsection simultaneously |
| **Adding cross-cutting skills but missing agent personal.md files** | Every cross-cutting skill (browser, caveman, caveman-compress, etc.) needs references in ALL 7 agent personal.md files — not just the prefill_boot.md. The main boot covers skill loading via prefill_messages_file, but each agent's personal.md is their identity doc with independent boot instructions. Run `grep -rn "browser\|caveman\|term-you-added" $(find ~/.hermes/agents -name "personal.md")` to catch gaps. |
| Self-improvement cycle skipped | Make it the final required output before user prompt |
| Profile-specific skills not loaded | Maintain profile-specific skill list in §1 |
| context-notes.md not updated | §5 is mandatory — save after all context loaded |
| Hermes CLI shim uses `#!/usr/bin/env python3` | Windows install only ships `python` (not `python3`). Fix once: change shim's first line to `#!/usr/bin/env python` at `C:\\Users\\germi\\AppData\\Local\\hermes\\hermes-agent\\hermes`. |
| Calling `hermes cronjob list` | Wrong subcommand — CLI uses `hermes cron list`. |
| **hermes update blocked by venv processes** | On Windows, Python processes lock `.pyd` native extension files in the hermes venv. `hermes update` fails when processes use the venv's python.exe. **Diagnosis**: `wmic process where "ExecutablePath like '%hermes-agent%venv%'" get ProcessId,CommandLine`. **Fix**: Kill blocking PIDs (gateway serve, copilotkit bridge) before update. **Auto-restart chain**: `shell:startup/Hermes_Gateway_unified.vbs` → `Hermes_Gateway.cmd` → `pythonw.exe -m hermes_cli.main gateway run`. The gateway daemon is separate from the desktop app — closing the app doesn't stop it. To prevent auto-restart during update: temporarily rename the VBS in `shell:startup`. After update, the VBS re-launches gateway on next login. **Also check**: `copilotkit_mcp_bridge.py` (stale zombie, kill it). The 3 MCP server "duplicates" per server type (Alpaca, Moomoo, Tradier, Time) are EXPECTED — each Hermes profile spawns its own MCP chain (uvx → uv → server → python). 3 profiles × 4 MCP servers × ~2 processes = ~24 MCP processes. |
| **MCP deprecation/removal leaves stale references** | When removing an MCP server/proxy, cleanup must cover: (1) Docker, (2) skills, (3) all 7 profile config.yaml files, (4) prefill_boot.md, (5) ALL 7 agent personal.md files (grep for mentions), (6) wrapper scripts, (7) guardrail hooks, (8) shell RC files (.bashrc, .bash_profile, .profile — export lines), (9) app-specific configs (.codex/config.toml model_provider/openai_base_url, .claude/settings.json, environment.d/*.conf), (10) cron jobs. **Process tree inheritance**: editing shell RC files does NOT clear env vars from already-running processes. Child processes inherit parent's env at spawn time. After cleanup, user must restart affected processes (Hermes gateway, Codex CLI, etc.) in a fresh terminal. Verify: `bash --noprofile --norc -c 'env | grep <stale-port>'` — if still present, parent process has them. Final sweep: `grep -rn <name\\|port> ~/.hermes ~/.bashrc ~/.bash_profile ~/.codex/config.toml` |
| **Telegram token conflict between profiles** | Two profiles sharing same Telegram bot token causes "refusing to start the duplicate" gateway error. Fix: ensure each profile has unique TELEGRAM_BOT_TOKEN in .env, or disable telegram on one profile. The cron profile should not share default's token. |
| **MCP process proliferation from multiple tabs** | Each Hermes desktop tab spawns its own MCP server stack (alpaca, moomoo, mcp-time, copilotkit, mcp-tradier). Multiple tabs = N× duplicates. Check with `Get-CimInstance Win32_Process` and kill extras. Root cause is per-session MCP spawning with no shared pool. See `references/process-proliferation.md`. |
| **OmniRoute container causes system-wide timeouts** | OmniRoute Docker container (port 20128) running Next.js dev server can cause ALL local operations to timeout — curl, filesystem reads, simple `ls` hang for 15s+. Happens even when config does NOT use OmniRoute as active provider. **Detection**: 3+ consecutive tool timeouts across different tools (terminal, browser, etc.) with no obvious single cause. **Fix**: `docker stop omniroute`, verify port 20128 shows only TIME_WAIT (no LISTENING). OmniRoute's Next.js dev server + Docker networking overhead = resource contention on Windows. **Pattern**: when multiple tool calls timeout with no common dependency, check Docker container resource usage first (`docker stats --no-stream`). Config does NOT need OmniRoute running — only stop if causing slowdowns. See `references/omniroute-docker-deployment.md`. |
| **Headroom proxy purge case study (2026-07-05)** | Removed Headroom.ai entirely: Docker containers purged, skills deleted, all configs (main + 6 profiles) cleaned, prefill_boot.md stripped, scripts removed, LiteLLM hooks cleaned. **Missed cleanup targets that persisted 6 days**: OPENAI_BASE_URL / ANTHROPIC_BASE_URL in .bashrc (lines 475-480) and .codex/config.toml model_provider.openai_base_url pointing to dead port 8787. Caused Codex "stream disconnected" errors. **Lesson**: grep ALL config files — not just main config. Check: .bashrc, .bash_profile, .profile, .codex/config.toml, any MCP configs, any profile configs. Process tree inheritance: editing .bashrc doesn't clear env from running Codex/Hermes processes — must restart in fresh terminal. See `references/headroom-cleanup-pattern.md` for full details. |

---

## Related Files
- `references/prefill-boot-current.md` — current full prefill_boot.md for reference
- `references/boot-verification-script.py` — automated boot health check
- `references/agent-coverage-pattern.md` — all 7 agent personal.md coverage for cross-cutting skill deployment
- `references/headroom-cleanup-pattern.md` — real-world Headroom proxy removal: stale .bashrc + .codex/config.toml references, process tree inheritance lesson
- `references/windows-python-cleanup-pattern.md` — Windows uv Python version cleanup, Docker CLI plugin cleanup, .local/bin audit

---

## Bootstrap Evolution History

| Date | Change |
|------|--------|
| 2026-06-07 | Added §0a Shared Notes (cross-agent comms) |
| 2026-06-07 | Added Honcho local Docker (fixed deriver) |
| 2026-06-08 | Added cross-profile Honcho sync (observationMode=full) |
| 2026-06-15 | Added Ruflo MCP (autopilot, AgentDB, embeddings) |
| 2026-06-16 | Added headroom proxy (localhost:8787) |
| 2026-06-17 | Added Pieces OS health check |
| 2026-06-26 | Added Headroom §2c + CCR retrieve plugin |
| 2026-06-27 | Added headroom-hermes-integration skill reference |
| 2026-06-27 (later) | Added CloakBrowser v0.4.4, mcp-time MCP server, gateway.multiplex_profiles: true |
| 2026-06-27 (later) | Added Claw Hub bridge pattern to universal-skills-bridge, 16 skills bridged |
| 2026-06-28 | Added skills consolidation step — single source of truth at `C:\\Users\\germi\\AppData\\Local\\hermes\\skills` (183 unique skills); copy missing from profiles, Claw Hub (.agents/skills), .claude/skills |
| 2026-07-04 | Added caveman output compression (7 skills in productivity/) to all 4 prefill_boot.md files. Added multi-profile wiring pattern to this skill's "Adding a New Boot Step" section. |
| 2026-07-05 | **Headroom purge** — removed headroom.ai entirely: Docker, skills, scripts, all 7 configs stripped, prefill_boot.md cleaned, LiteLLM hooks deleted. Caveman promoted to LOAD FIRST. **Codex unwrapped** — rufl0 MCP + codex_gpt55_autoraise removed. |
| 2026-07-05 (later) | **Browser + caveman-compress deployed to ALL 7 agents** — added `browser` and `caveman-compress` skills to all 4 prefill_boot.md files AND all 7 agent personal.md files. Discovered that jarvis/moomoo-stocks/moomoo-crypto personal.md had stale headroom refs. **Pitfall captured**: adding cross-cutting skills requires updating BOTH prefill_boot.md AND all agent personal.md files. |
| 2026-07-10 | **Headroom stale refs fix** — `.bashrc` export lines + `.codex/config.toml` model_provider survived July 5 purge. Codex error: "stream disconnected" on localhost:8787. Expanded pitfall: shell RC files + app configs (.codex/, .claude/) are cleanup targets. Added `references/headroom-cleanup-pattern.md`. Process tree inheritance lesson: editing .bashrc doesn't clear already-running process env. |
| 2026-08-06 | **Profile count correction**: The Profile-Specific Boot Variations table and "all 7 agent personal.md files" references are STALE. Only 3 profiles exist on disk: `default`, `hermes-trading`, and legacy root cron. Only 2 agent personal.md files exist. The deleted profiles (cloudforge, moomoo, alpaca-crypto, jarvis) should be removed from all tables and verification commands. **Buzz Desktop production deployment** discovered: pre-built Tauri binary can be launched directly against Docker Compose relay stack. Added section to `acp-agent-setup` skill. |