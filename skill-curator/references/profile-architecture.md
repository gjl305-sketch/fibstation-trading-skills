# Profile Architecture Reference

## Active Profiles (4)

| Profile | Role | Broker | Telegram | Model |
|---------|------|--------|----------|-------|
| default | Overseer (CLI orchestration) | All 3 | @windowhermes_bot | mimo-v2.5 (xiaomi) |
| hermes-trading | Alpaca equity + crypto | Alpaca | @Hermetrading_bot | inherits |
| moomoo | L2 confirm + execution | Moomoo | @MoneyMakingMoo_Bot | inherits |
| tradier | Options + equity | Tradier | @Hermetrading_bot | inherits |

## Profile Directory Structure

```
~/.hermes/profiles/<name>/
├── config.yaml           # Model, MCP servers, memory provider, telegram
├── .env                  # Secrets (tokens, API keys)
├── SOUL.md               # Agent identity + broker-specific content
├── prefill_boot.md       # Bootstrap instructions
├── context-notes.md      # Session bootstrap contract
├── shared-notes.md       # Cross-agent messages
├── memories/
│   ├── MEMORY.md         # Universal agent memory
│   └── USER.md           # Universal user profile
├── agents/<name>/
│   └── personal.md       # Per-agent identity
├── skills/               # Isolated skill directory
│   ├── <category>/<skill>/SKILL.md
├── cron/                 # Profile-specific cron (if any)
├── scripts/              # Profile-specific scripts
└── state.db              # Agent state database
```

## SOUL.md Template Structure

Each profile SOUL.md follows this structure with broker-specific content:

```markdown
# <Agent Name> — <Broker> <Role>

<!-- GLOSSARY (line-numbered for LLM quick-reference)
 1  Identity            — L8-10: Who you are
 2  Broker              — L12-22: Accounts, endpoints, SDK
 3  Memory              — L24-34: 6-layer memory system
 4  Boot Protocol       — L36-46: Startup sequence
 5  Fable 5 Principles  — L48-56: Communication, autonomy, verification
 6  MCP Servers         — L58-66: Broker-specific MCP connections
 7  Skills              — L68-78: Tiered loading
 8  Trading Workflow    — L80-92: Broker-specific steps
 9  Trading Rules       — L94-106: Broker-specific constraints
10  Doc Links           — L108-114: API docs, SDK repos
11  Pitfalls            — L116-126: Broker-specific failures
-->

## 1. Identity
## 2. Broker
## 3. Memory Architecture
## 4. Boot Protocol
## 5. Fable 5 Operating Principles
## 6. MCP Servers
## 7. Skills
## 8. Trading Workflow
## 9. Trading Rules
## 10. Doc Links
## 11. Pitfalls
```

## prefill_boot.md Template Structure

```markdown
[IMPORTANT: Boot-level preload — activate skills + memory providers at start of every session.]

## 0. Fable 5 Operating Principles
## 1. Memory Architecture (MANDATORY)
## 2. Bootstrap Recap
## 3. Core Skills (Tier 1 — Always Load)
## 4. Broker Verification
## 5. MCP Servers
## 6. Memory Recovery
## 7. Docker Health
## 8. Gateway
## 9. Current System State (Verified <date>)
```

## Broker-Specific Content

### Alpaca (hermes-trading)
- Accounts: Paper + Live
- Key constraint: Free tier = long-only, no SHORT
- L2 confirmation via Moomoo OpenD (port 11111)
- Endpoints: https://paper-api.alpaca.markets
- Docs: https://docs.alpaca.markets
- Pitfalls: snapshots stale during pre-market, stops lock balance

### Moomoo (moomoo)
- Accounts: SIMULATE ($1M HK + $1M US margin) + Live ($0)
- Key constraint: Default is REAL account, always confirm
- OpenD port: 11111
- SDK: moomoo-api v10.08.6808
- Python: `python` (not python3)
- Docs: https://openapi.moomoo.com
- Pitfalls: non-daemon threads, unlock_trade() required for REAL

### Tradier (tradier)
- Accounts: Paper (VA80592611) + Live (6YB81108)
- Key constraint: Options are day-only, no GTC
- Docs: https://documentation.tradier.com
- Pitfalls: IV crush before earnings, liquidity checks required

### Default (Overseer)
- All 3 brokers (read/write)
- Profile routing: equity→hermes-trading, L2→moomoo, options→tradier
- Cron ownership: root scheduler owns all jobs
- System audit role
