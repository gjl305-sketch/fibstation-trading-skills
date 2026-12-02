# Universal Agent Communication System — Protocol Specification

*Created from 2026-06-26 session where user asked about universal agent notes and personal.md files. System was already deployed; this reference documents the protocol for future sessions.*

---

## Overview

When running multiple Hermes agents/profiles, a shared communication layer enables cross-agent context recovery, session continuity, and multi-bot Telegram integration.

**Files:**
- `$HERMES_HOME/shared-notes.md` — Universal message board (session log, pending actions, bot registry)
- `$HERMES_HOME/agents/<name>/personal.md` — Per-agent identity, role, status, notes to others
- `prefill_boot.md` §0a — Mandates loading all 3 + Honcho + Ruflo on every boot

**Active agents (2026-06-26):**
| Agent | Profile | Role | Model | Telegram |
|-------|---------|------|-------|----------|
| `hermes` | default | CLI orchestrator | deepseek/deepseek-v4-flash | Routes through gateway |
| `hermes-trading` | hermes-trading | Trading bot / Telegram | xiaomi/mimo-v2.5 | @Hermetrading_bot (52 channels) |

---

## File Specifications

### 1. shared-notes.md

**Purpose:** Cross-agent message bus, session history, pending actions, Telegram bot registry.

**Format:**
```markdown
# Shared Notes — Universal Agent Communication

> Every Hermes agent reads this on boot and writes session summaries here.
> Tag entries with `[agent-name]` so others know who wrote what.
```

**Required sections:**
- **Active Agents** — Table with agent, profile, role, model, Telegram
- **Agent Directories** — Path pattern: `agents/<agent-name>/personal.md`
- **Session Log** — `[YYYY-MM-DD HH:MM] [agent-name] Summary` format
- **Pending Actions** — `[agent-name] TODO:` items for other agents
- **Cross-Agent Messages** — `@agent-name: message` format
- **Telegram Bot Setup** — Per-agent bot registry with token locations

**Write protocol:** Every agent appends to session log on boot with current status. Writes pending actions when delegating. Adds cross-agent messages for coordination.

### 2. agents/<name>/personal.md

**Purpose:** Per-agent identity, responsibilities, current status, known issues, notes to others.

**Format:**
```markdown
# <Agent-Name> — <Role>

## Identity
- **Name:** <Agent-Name>
- **Role:** <Role description>
- **Profile:** <profile-name>
- **Current model:** <model-id>
- **Telegram Bot:** <bot-handle or "Routes through gateway">

## Responsibilities
- <Bullet list of core duties>

## <Domain-Specific Setup>
(e.g. Trading Setup, Communication, etc.)

## Current Status (<date> ~<time> <TZ>) — <model>
- ✅/❌/⚠️ Status items with timestamps

## Known Issues
- Numbered list

## Notes to Other Agents
- Free-form messages to specific agents
```

---

## Boot Protocol (prefill_boot.md §0a)

**Mandatory load sequence on EVERY session start:**

1. Load `prefill_boot.md` (this file)
2. Load `context-notes.md` (local bootstrap contract)
3. Load `shared-notes.md` (cross-agent context)
4. Load `agents/<self>/personal.md` (own identity)
4. Load Honcho peer card (30+ user facts, cross-profile synced)
5. Initialize **Ruflo** (autopilot, AgentDB, embeddings, neural, swarm)
6. Load **11 boot skills** + profile-specific skills
7. Verify **Headroom chain**: Hermes → `localhost:8787` → OpenRouter
8. Confirm **Moomoo OpenD** (11111) + **Dashboard** (8767) healthy
9. Confirm **Alpaca MCP** connected (paper + live endpoints)
10. Confirm **Chrome DevTools MCP** available for browser automation
11. Run self-improvement cycle → proactively offer suggestions

**Critical:** The recap MUST end by asking the user what they want to work on.

---

## Cross-Profile Honcho Sync

**Configuration** (in `honcho.json` per profile):
```json
{
  "hosts": [
    {"name": "default", "observationMode": "full", "contextCadence": 1, "dialecticDepth": 2},
    {"name": "hermes-trading", "observationMode": "full", "contextCadence": 1, "dialecticDepth": 2},
    ...
  ]
}
```

- `observationMode: full` = bidirectional user+AI (me+others)
- `contextCadence: 1` = inject context every session
- `dialecticDepth: 2` = 2 rounds of reasoning on context

**Result:** Both `default` and `hermes-trading` profiles return identical 30+ fact user peer card. Honcho deriver processes queue across all 7 hosts.

---

## Telegram Bot Spawning (Per Agent)

**Each agent can have its own bot:**

1. Create bot via @BotFather on Telegram
2. Add to that profile's `.env`: `TELEGRAM_BOT_TOKEN=<token>`
3. Add to that profile's `config.yaml`:
   ```yaml
   telegram:
     bot_token: ${TELEGRAM_BOT_TOKEN}
     chat_id: <optional-specific-chat-id>
   ```
4. Restart gateway: `hermes gateway restart`

**Current state:**
- `hermes-trading`: @Hermetrading_bot (52 channels, connected via hermes-trading gateway)
- `hermes` (default): No dedicated bot — routes through default gateway
- To add for `hermes`: repeat steps above using default profile's `.env` + config

---

## Verification Checklist (Every Boot)

- [ ] `shared-notes.md` exists at `$HERMES_HOME/shared-notes.md`
- [ ] `agents/<self>/personal.md` exists and is current
- [ ] `prefill_boot.md` §0a explicitly lists this 4-file load sequence
- [ ] Honcho peer card returns 30+ facts for both profiles
- [ ] Cross-profile sync verified: `honcho_profile(peer="user")` identical on both
- [ ] Session log in `shared-notes.md` updated with current session start

---

## Common Traps

| Trap | Fix |
|------|-----|
| **Forgetting to load shared-notes.md** | It's in the bootstrap contract — follow it literally |
| **Not updating personal.md after session** | Write session summary before ending; other agents depend on it |
| **Writing to shared-notes without tag** | Always use `[agent-name]` prefix so others know the source |
| **Assuming cross-profile sync is instant** | Honcho `contextCadence: 1` = next session; use `honcho_profile` for immediate check |
| **Bot token in wrong profile** | Each profile has its own `.env` — put bot token in the profile that runs the gateway for that agent |

---

## Live Files (as of 2026-07-11)

| File | Size | Last Updated |
|------|------|--------------|
| `shared-notes.md` | 18.2K chars | 2026-07-11 (this session) |
| `agents/default/personal.md` | 6.5K chars | 2026-07-11 |
| `agents/hermes-trading/personal.md` | 8.5K chars | 2026-07-11 |
| `agents/moomoo-stocks/personal.md` | 8.1K chars | 2026-07-11 |
| `agents/tradier/personal.md` | 8.3K chars | 2026-07-11 (NEW) |
| `prefill_boot.md` | 12.7K chars | 2026-07-11 |
| `context-notes.md` | 3.1K chars | 2026-07-11 |

---

## Profile Architecture (2026-07-11 Correction)

**Active profiles: 4 total (3 trading + 1 new Tradier)**
| Profile | Role | Brokers | Telegram |
|---------|------|---------|----------|
| `default` | Hermes-Overseer (CLI orchestration) | All 3 | @windowhermes_bot |
| `hermes-trading` | Alpaca equity + crypto | Alpaca | @Hermetrading_bot |
| `moomoo` | Moomoo L2 confirm → Alpaca exec | Moomoo + Alpaca | @MoneyMakingMoo_Bot |
| `tradier` | Tradier brokerage (options/equity) | Tradier | @Hermetrading_bot |

**Critical**: User explicitly corrected "only 3 hermes profiles" multiple times. The 3 **trading** profiles are: default, hermes-trading, moomoo. The `tradier` profile is a NEW addition for Tradier brokerage API. Previous sessions incorrectly counted 5-6 profiles (cloudforge, alpaca-crypto, jarvis, moomoo-crypto, moomoo-stocks as separate) — those are agent sub-identities, not Hermes profiles.

---

## xAI Voice Agent Architecture (2026-07-11)

**xAI Realtime WebSocket NOT accessible with standard API key** — requires separate realtime access grant.

**Working architecture (tested):**
```
xAI Chat Completions (grok-4.3) → Edge-TTS (en-US-AriaNeural) → FFmpeg OGG Opus (32k, 16kHz, mono) → Telegram voice messages
```

**Files:**
- `scripts/xai_simple_voice_agent.py` — Working standalone (loads system prompt from XAI_VOICE_SYSTEM_PROMPT.md)
- `scripts/XAI_VOICE_SYSTEM_PROMPT.md` — System prompt with 4-profile architecture, Ross rules, voice optimization
- `scripts/xai_cron_jobs.json` — Cron configs for all 4 profiles + weekend crypto

**Cron schedule:**
- Equity: `*/5 4-20 * * 1-5` (every 5 min, 4AM-8PM ET Mon-Fri) on all 4 profiles
- Crypto weekends: `*/15 * * * 6,0` (every 15 min Sat-Sun) on default profile

---

## OmniRoute Deployment Pattern (2026-07-11)

**npm install fails on Windows** (native module compilation: `ruflo`, `@claude-flow/cli`, `omniroute` — tar ENOENT errors, ENOTEMPTY).

**Working approach: Docker**
```bash
docker run -d --name omniroute --restart unless-stopped --stop-timeout 40 \
  -p 20128:20128 -v "$USERPROFILE/.omniroute:/app/data" \
  -e INITIAL_PASSWORD="Mi@mi1987" \
  diegosouzapw/omniroute:latest
```

**Auto-startup chain**: Windows Login → Docker Desktop (registry Run key) → Docker daemon → OmniRoute container (unless-stopped)

**Hermes integration**: Add as custom provider in `model_catalog` for all profiles:
```yaml
model_catalog:
  providers:
    omniroute:
      base_url: "http://localhost:20128/v1"
      api_key_env: "OMNIROUTE_API_KEY"
      models: ["auto", "omniroute/*"]
```

---

## Hardcoded Symbols Removal Pattern (2026-07-11)

**Files fixed:** `multi_broker_stream.py`, `live-data-feed.py`, `insider_pulse_engine.py`

**Pattern:**
```python
# BEFORE (hardcoded)
DEFAULT_SYMBOLS = ["SPY", "AAPL", "QQQ", "BTC/USD", "ETH/USD"]
symbols = ["SPY,AAPL,QQQ"]  # fallback

# AFTER (dynamic only)
DEFAULT_SYMBOLS = []  # Empty — all symbols from scanners
# TradierDataStreamer: symbols="" (empty string, not fallback)
# get_dynamic_symbols() returns scanner results or empty set
```

**Rule**: NO hardcoded tickers anywhere. All symbols from TradingView scanners, Ross scanner, or live-ross-scan.py.

---

## Common Traps (Updated)

| Trap | Fix |
|------|-----|
| **Profile count drift** | User said "3 profiles" 3+ times — always verify `ls ~/.hermes/profiles/` before assuming |
| **xAI Realtime WebSocket access** | Standard API key ≠ realtime access. Use Chat Completions + TTS instead |
| **npm global installs on Windows** | Native modules fail. Use Docker or npx wrappers. Don't fight npm tar ENOENT. |
| **Cron job duplication** | 208 jobs across profiles = 4x duplication. Cloudforge = active scheduler (31/31 enabled). Default = disabled duplicates. |
| **System prompt in script vs file** | Embedded SYSTEM_PROMPT constant breaks when prompt evolves. Load from XAI_VOICE_SYSTEM_PROMPT.md at runtime. |

---

## Related Skills

- `self-improving-agent` — Bootstrap ritual, self-reflection, skill update process
- `honcho` — Local Docker setup, cross-profile sync, peer card queries
- `ruflo` — Autopilot, AgentDB, embeddings, neural patterns
- `trading` (multiple) — Automated trading bot architecture, momentum scalping, multi-broker