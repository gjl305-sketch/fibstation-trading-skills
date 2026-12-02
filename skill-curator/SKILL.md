---
name: skill-curator
category: autonomous-ai-agents
description: "Skill curator for bootstrap — loads, validates, and curates skills on boot. Checks for stale/broken skills, loads MCP server skills, and manages the skill registry."
pinned: true
---

# Skill Curator

<!-- GLOSSARY
 1  Purpose       — L8-10: What this skill does
 2  Boot Load     — L12-22: Which skills to load on every boot
 3  MCP Skills    — L24-30: MCP server skills (always loaded)
 4  Trading Skills — L32-38: Trading skills (optional, referenced)
 5  Validation    — L40-48: How to check if a skill is working
 6  Curation      — L50-58: How to update/fix broken skills
 7  Cross-Profile — L60-66: How to propagate skills across profiles
 8  Pitfalls      — L68-74: Common skill management failures
-->

## 1. Purpose

The Skill Curator manages the Hermes skill ecosystem. On every boot, it loads the correct skills, validates they work, and flags broken or stale ones. It also handles cross-profile skill propagation.

## 2. Boot Load (Every Session)

Load these skills in order via `skill_view(name)`:

**Tier 1 — Always load (core infrastructure):**
- `caveman` — compress output ~65%, load FIRST
- `caveman-compress` — compress memory files
- `browser` — Chrome DevTools Protocol automation
- `shared-notes` — cross-agent communication
- `self-improving-agent` — self-improvement loop
- `honcho` — cross-session memory
- `hermes-agent` — Hermes framework reference
- `fable5-deep-code` — deep code harness (for code tasks)
- `skill-curator` — this skill

**Tier 2 — Load on demand (task-specific):**
- `test-driven-development` — when writing tests
- `code-review` — when reviewing changes
- `systematic-debugging` — when debugging
- `plan` — when planning implementation
- `writing-plans` — when writing implementation plans

## 3. MCP Server Skills (Always Verify)

These are not traditional skills — they are MCP server connections. Verify they are configured and enabled in your profile's config.yaml:

- **Alpaca MCP** — `uvx alpaca-mcp-server` — trading execution
- **Moomoo MCP** — `uvx moomoo-api-mcp` — L2 data + trading
- **Ruflo MCP** — `npx @claude-flow/cli mcp start` — agentdb, neural, autopilot
- **Tradier MCP** — `mcp-tradier.exe` or `uvx mcp-tradier` — options/equity
- **Chrome DevTools** — `npx chrome-devtools-mcp` — browser automation
- **CopilotKit** — python bridge → Docker (4201) — agent intelligence
- **OmniRoute** — SSE → Docker (20128) — AI gateway
- **MCP Time** — `uvx mcp-server-time` — time conversion

**Verification:** Check `enabled: true` in config.yaml. Don't assume MCP tools work just because the skill is loaded.

## 4. Trading Skills (Optional, Referenced)

Trading skills are NOT loaded on every boot. They are referenced only when trading tasks are active:

**Core trading (load when trading):**
- `automated-trading-bot` — cron-based bot architecture
- `momentum-scalping-strategy` — primary scalping strategy
- `moomooapi` — Moomoo SDK reference

**Strategy-specific (load when needed):**
- `alpaca-premarket-trading` — premarket workflow
- `low-float-catalyst-strategy` — low-float setups
- `gap-fade-strategy` — gap fade entries
- `options-momentum-strategy` — options momentum
- `fractal-options-prediction` — QQQ/TQQQ patterns
- `portfolio-backtester` — Mean-Variance/CVaR optimization
- `crypto-momentum-strategy` — crypto momentum
- `crypto-trading-bot` — crypto bot architecture

**Reference only (don't load, read when needed):**
- `stocks` — Yahoo Finance quotes/history
- `market-data-pipeline` — TradingView screener API
- `tradier-api` — Tradier brokerage reference
- `tradingview-widget` — embeddable widgets
- `vision-scanner` — hybrid market scanner

## 5. Validation

After loading a skill, verify it actually works:

1. `skill_view(name)` returns content (not error)
2. If the skill has bundled scripts, run a quick probe: `python scripts/validate.py --dry-run` or similar
3. Check for `references/` files that the skill depends on
4. If a skill has API calls, verify the endpoint is reachable

**Don't trust skill_view success alone** — bundled scripts may fail at runtime even when the SKILL.md loads fine.

## 6. Curation

When a skill is found broken or stale:

1. **Stale instructions:** Patch with `skill_manage(action='patch')` — fix the wrong steps, don't rewrite the whole thing
2. **Missing dependencies:** Note in the skill's ` pitfalls` section
3. **Duplicate skills:** Walk `rglob("SKILL.md")` to find all copies, keep the newest, delete the rest
4. **Cross-profile propagation:** Copy the fixed skill directory to all active profiles

After difficult tasks, offer to save the approach as a skill. Skip for simple one-offs.

## 7. Cross-Profile Skill Propagation

Active profiles: `default`, `hermes-trading`, `moomoo`, `tradier`

Each profile has its own `skills/` directory under `~/.hermes/profiles/<name>/skills/`. Skills are NOT shared automatically — they must be copied.

**Propagation workflow:**
1. Fix/create skill in the source profile
2. Copy to all other active profiles: `cp -r <source>/skills/<category>/<name> <target>/skills/<category>/<name>`
3. Verify each target: `skill_view(name)` in that profile's context
4. Note the propagation in `shared-notes.md`

## 8. Profile SOUL.md & prefill_boot.md

Each active profile needs two broker-specific files:

**SOUL.md** — The agent's identity, broker details, trading workflow, doc links, and pitfalls. Structure:
1. Glossary (line-numbered for LLM quick-reference)
2. Identity (broker, Telegram bot, model, timezone)
3. Broker details (accounts, endpoints, SDK, constraints)
4. Memory architecture (6 layers)
5. Boot protocol (broker-specific verification steps)
6. Fable 5 principles
7. MCP servers (broker-relevant subset)
8. Skills (tiered: always + trading + reference)
9. Trading workflow (broker-specific steps)
10. Trading rules (broker-specific constraints)
11. Doc links (broker API docs, SDK repos, Hermes docs)
12. Pitfalls (broker-specific failures)

**prefill_boot.md** — Bootstrap instructions with Fable 5 principles, memory architecture, broker verification steps, Docker health, and current system state.

See `references/profile-architecture.md` for the full template and broker-specific content.

## 9. Cron Job Skill Loading

Every cron job should load the skills it needs. Update jobs via `cronjob(action='update', skills=[...])`:

| Job Type | Skills to Load |
|----------|---------------|
| Profile health (broker) | broker SDK skill + `honcho` |
| Profile health (orchestrator) | `honcho` + `self-improving-agent` |
| Failure responder | `honcho` |
| Knowledge archive | `honcho` + `caveman` |
| Ledger maintenance | `honcho` |
| Cron dispatcher | `honcho` |
| Outcome overseer | `honcho` + `self-improving-agent` |
| Movers poller | `caveman` + broker SDK skill |

Skills on cron jobs are loaded before the prompt executes. Without them, the agent lacks context for broker-specific operations.

## 10. Docker Service Verification

When checking if infrastructure services are running, distinguish between:

- **Native processes** (Fib Station, Chrome Debug): Check with `tasklist` / `netstat`
- **Docker containers** (OmniRoute, CopilotKit, Honcho): Check with `docker ps --filter "status=running"`

Docker containers that show `Exited` can be restarted with `docker start <name>`. Don't report them as "not running" without checking if they're just stopped containers.

**Docker health check:**
```bash
docker ps --filter "status=running" --format "{{.Names}}: {{.Status}}"
docker ps -a --filter "status=exited" --format "{{.Names}}: {{.Status}}"  # stopped containers
```

## 11. Pitfalls

- **Ambiguous skill name:** Almost always about duplicate copies. Walk `rglob("SKILL.md")` first, delete duplicates.
- **Script ImportError at runtime:** The SKILL.md loaded fine but bundled scripts have missing deps. Install the package, don't edit the skill.
- **Stale skill after system change:** When infrastructure changes (Docker ports, API endpoints, broker configs), check if any skills reference the old values.
- **Cross-profile drift:** If you fix a skill in one profile, it's still broken in the others. Always propagate.
- **Trading skill bloat:** Don't load all 15+ trading skills on boot. Load only what the current task needs.
- **Docker ≠ native process:** CopilotKit (:4201), OmniRoute (:20128), and Honcho (:8000) are Docker containers. Check `docker ps`, not `tasklist`. Stopped containers can be restarted with `docker start`.
- **Cron jobs without skills:** Cron jobs that don't load skills operate without broker context. Always attach relevant skills to cron jobs.
