---
name: multi-agent-gateway-architecture
description: Run multiple Hermes gateway profiles as a coordinated trading-agent team. Each agent has a dedicated account (Alpaca/Moomoo), asset class (stocks/crypto), Telegram bot, and role definition. All share scripts, logging, dashboard, and skills but operate independently.
version: 1.0.0
author: Hermes Agent
tags: [multi-agent, gateway, profiles, trading, architecture]
---

# Multi-Agent Gateway Architecture

## When This Skill Applies

- User asks to create a new trading agent with its own account and Telegram bot
- Adding a Moomoo or Alpaca crypto/stocks agent alongside existing ones
- Setting up shared logging with source tags across multiple agents
- Wiring multiple Telegram bots to the same channel
- Creating agent-specific bootstrap files, SOUL.md, and personal.md

## Core Pattern

Each trading agent = one Hermes gateway profile with:

```
profiles/<agent-name>/
├── config.yaml      # Telegram bot token, MCP servers, model
├── .env             # Account-specific credentials (optional)
├── skills/          # Copied from root skills dir if needed
├── scripts/         # Symlink or copy from root scripts/
├── cron/jobs.json   # Agent-specific cron jobs
└── gateway_state.json  # Runtime state
```

All agents share:
- `/scripts/` — same 550+ scripts loaded from single source
- `logs/decision_log.jsonl` — with `source: "[agent-name]"` per-line tag
- `agents/<agent-name>/personal.md` — role-specific identity
- `shared/universal/prefill_boot.md` — universal bootstrap template
- Dashboard v3 at port 8767 — single pane showing all agents
- `skills/` — all skills available; agent loads primary set on boot

## Typical 4-Agent Layout (Current Active Architecture)

| Agent | Profile | Account | Asset | Telegram Bot | Primary Script |
|-------|---------|---------|-------|-------------|---------------|
| hermes (orch) | default | — | Orchestration | @windowhermes_bot | CLI, delegate_task |
| hermes-trading | hermes-trading | Alpaca | Equities + Crypto | @Hermetrading_bot | ross-scalper.py |
| moomoo-stocks | moomoo | Moomoo | Equities (L2) | @MoneyMakingMoo_Bot | Moomoo SDK orders |
| tradier-trader | tradier | Tradier | Options/Equities | @Hermetrading_bot | tradier API |

**Deprecated/Inactive profiles:** cloudforge (was scheduler, now root cron), alpaca-crypto (merged into hermes-trading), jarvis (voice bot, not trading), moomoo-crypto (merged into moomoo-stocks).

**Profile-to-Agent mapping** is 1:1. Each agent needs a `agents/<agent-name>/personal.md` — the identity contract. See `references/canonical-profile-registry.md` for the full per-path reference (config.yaml, personal.md, .env locations).

## Setup Steps

### 1. Create Profile Directory
```bash
mkdir -p /c/Users/germi/AppData/Local/hermes/profiles/<name>/{scripts,skills,cron,memories}
```

### 2. Create config.yaml
Minimal gateway profile config:
```yaml
agent:
  api_max_retries: 3
  clarify_timeout: 600
  max_turns: 120

model:
  default: deepseek/deepseek-v4-flash
  provider: openrouter

mcp_servers:
  <platform>:
    transport: stdio
  headroom:
    transport: stdio

telegram:
  token: "<TELEGRAM_BOT_TOKEN>"
  allowed_chats: ""
  channel_prompts: {}
  extra:
    rich_messages: true
```

Token source: Create bot via @BotFather, paste token into config.yaml.

### 3. Create personal.md
Place in `agents/<name>/personal.md` with:
- Identity statement (who I am, what I do)
- Account/platform details
- Tools loaded on boot (MCP servers)
- Primary skills (auto-loaded)
- Available on-demand skills (all 15 trading skills listed)
- Primary scripts
- Logging config (source tag for decision_log.jsonl)
- Schedule (session hours)
- Core rules

### 4. Wire to Dashboard
Dashboard v3's AGENT_STATE, AGENT_INFO, and PROFILE_GATEWAYS must be updated:
```python
# In dashboard-server-v3.py, update 3 dicts:
AGENT_STATE["<agent-name>"] = {"status": "online", "model": "...", "account": "Alpaca", "focus": "stocks"}
AGENT_INFO["<agent-name>"] = {"name": "...", "bot": "@...", "profile": "...", "model": "...", "role": "..."}
PROFILE_GATEWAYS["<profile>"] = HERMES_HOME / "profiles" / "<profile>" / "gateway_state.json"
```

### 5. Add to Shared-Notes
```markdown
| `<agent-name>` | `<profile>` | `<model>` | Gateway | @TelegramBot | `<focus>` |
```

### 6. (Legacy) Start Individual Gateway  
```bash
hermes gateway start --profile <profile-name>
```
Each profile runs as its own gateway process, with its own port and Telegram connection. Requires N processes for N agents.

### 6. (Recommended) Start Multiplexed Gateway
```yaml  
# In config.yaml:
gateway:
  multiplex_profiles: true
```
With `multiplex_profiles: true`, ONE gateway process serves ALL profiles. All Telegram bots come online with a single command:
```bash
hermes gateway start
```
No need for `--profile` flags. Profile switching happens automatically based on conversation context. Each profile retains its own config.yaml, state, skills, and bot token — they just share one process.

**Set via CLI:**
```bash
hermes config set gateway.multiplex_profiles true
```

## Browser Automation Backend

Each agent can use one of three browser backends for web tasks:

| Backend | Best For | Caveats |
|---------|----------|---------|
| Chrome DevTools MCP | General browsing, debugging | Detected by anti-bot sites |
| CloakBrowser | TradingView, broker dashboards, anti-bot sites | ~200MB download on first run |
| Docker CloakBrowser | Server-mode persistent CDP | Docker Desktop required |

**CloakBrowser** (`pip install cloakbrowser`) is a drop-in Playwright replacement with 58 C++ source-level patches that passes 30/30 bot detection tests (Cloudflare Turnstile, reCAPTCHA v3 0.9, FingerprintJS). Use it for any site where Chrome DevTools MCP fails due to bot protection.

```python
from cloakbrowser import launch
browser = launch(headless=True, humanize=True)
page = browser.new_page()
page.goto("https://scanner.tradingview.com/america/scan")
data = page.evaluate("() => JSON.parse(document.body.textContent)")
browser.close()
```

## MCP Server Installation

Install community MCP servers for additional agent capabilities:

```bash
# Time server — timezone-aware time + conversion
hermes mcp add mcp-time --command uvx --args mcp-server-time

# Verify
hermes mcp test mcp-time
```

Tools are auto-prefixed (`mcp_time_get_current_time`, `mcp_time_convert_time`) and available in all conversations after restart.

## Logging Convention

Every agent writes to the SAME decision_log.jsonl with a source tag:

```json
{"ts": "2026-06-27T23:15:00Z", "source": "alpaca-stocks", "action": "enter", "symbol": "AAPL", ...}
{"ts": "2026-06-27T23:16:00Z", "source": "moomoo-crypto", "action": "scan", "symbol": "BTC/USD", ...}
```

Source tag values: `alpaca-stocks`, `alpaca-crypto`, `moomoo-stocks`, `moomoo-crypto`

Dashboard reads unfiltered for composite view, or filters by source for per-agent views.

## Skill Loading Convention

Each agent's personal.md lists two skill sets:

**Primary (auto-loaded on boot):**
The 6-8 skills the agent needs to do its core job (momentum-scalping-strategy for stocks, crypto-trading-bot for crypto, market-timestamp-calendar for all, etc.)

**Available On-Demand:**
All 15+ trading skills listed so the agent knows they exist and can load them via `skill_view(name)` when the task requires it. This prevents "I don't know how to do that" when the tooling exists but wasn't pre-loaded.

## Prefill Boot Convention

All agents share `shared/universal/prefill_boot.md` with `[AGENT_NAME]` and `[PROFILE_NAME]` placeholders. Each agent's boot substitutes its identity and loads:
1. market-timestamp-calendar → determines current session
2. shared-notes → reads cross-agent messages
3. personal.md → its own identity
4. Primary skills from personal.md
5. MCP verification (its platform + headroom + chrome)
6. Account check (positions, P&L)
7. Session-specific scanner activation

## Common Pitfalls

| Pitfall | Prevention |
|---------|------------|
| Gateway restart doesn't pick up new config | Task Scheduler auto-respawns gateway on old PID. After `hermes gateway stop`, confirm PID is gone (`tasklist | grep pythonw`), then start fresh. |
| Same Telegram token for multiple profiles | Each profile needs its own bot. Create via @BotFather |
| Profile can't find scripts | Cron jobs with no_agent=true look in `profiles/<name>/scripts/`, not root `/scripts/`. Copy or symlink |
| Duplicate cron execution | Enable jobs in only ONE profile. cloudforge is the designated scheduler |
| Missing source tag in logs | Every log_decision() call must include `source="<agent-name>"` |
| Dashboard shows stale agent data | AGENT_STATE is static — update the dict when adding/removing agents |
| yaml.safe_load truncates Telegram tokens at `:` | See `references/telegram-token-yaml-edge-case.md` — use raw line parsing |
| Adding MCP servers to all profiles manually is error-prone | See `references/cross-profile-mcp-deployment.md` — use Python YAML batch update |