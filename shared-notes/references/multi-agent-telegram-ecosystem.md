# Multi-Agent Telegram Bot Ecosystem

## Architecture

Three Hermes agents, each with their own Telegram bot, all in one shared group.

```
  Telegram Group "Hermes HQ"
  ┌────────────────────────────────────┐
  │  @HermesCLI_bot                    │
  │  @Hermetrading_bot                 │
  │  @HermesCloudforge_bot             │
  │                                    │
  │  User: @hermes check system        │
  │  @HermesCLI_bot: ✅ Boot loaded... │
  │  User: @trading any gaps?          │
  │  @Hermetrading_bot: Scanned 0...   │
  │  User: @cloudforge deploy status   │
  │  @HermesCloudforge_bot: All good   │
  └────────────────────────────────────┘
        │           │           │
   ┌────▼────┐ ┌────▼────┐ ┌───▼──────┐
   │ default │ │trading  │ │cloudforge│
   │ profile │ │ profile │ │ profile  │
   └─────────┘ └─────────┘ └──────────┘
```

## Why Multi-Bot vs Single Bot

| Aspect | Single Bot (one for all) | Multi-Bot (one per agent) |
|--------|------------------------|---------------------------|
| @mention routing | ❌ Impossible | ✅ @agent-name routes to specific agent |
| Independent operation | ❌ One bot down = all down | ✅ Each bot independent |
| Message attribution | ❌ Can't tell which agent sent | ✅ Bot username shows which agent |
| Per-agent config | ❌ Single token/env | ✅ Each profile has its own .env |
| Gateway complexity | Simple | Slightly more (multi-bot registration) |

## Setup Steps

### 1. Create Bots via @BotFather
- `/newbot` → Name: "Hermes CLI" → Username: `@HermesCLI_bot`
- `/newbot` → Name: "Hermes Trading" → Username: `@Hermetrading_bot`  
- `/newbot` → Name: "Hermes Cloudforge" → Username: `@HermesCloudforge_bot`
- Save all 3 tokens from BotFather

### 2. Create Shared Telegram Group
- Create a new group (e.g. "Hermes HQ")
- Add all 3 bots as admins
- Note the chat ID (negative number, get via @chat_id_bot or check gateway logs)

### 3. Configure Each Profile

**default profile** (`$HERMES_HOME/config.yaml`):
```yaml
telegram:
  allowed_chats: '-1001234567890'  # group chat ID
  extra:
    rich_messages: true
  reactions: true
  token: <DEFAULT_BOT_TOKEN>
```

**hermes-trading profile** (`$HERMES_HOME/profiles/hermes-trading/config.yaml`):
```yaml
telegram:
  allowed_chats: '-1001234567890'
  extra:
    rich_messages: true
  reactions: false
  token: <TRADING_BOT_TOKEN>
```

**cloudforge profile** (`$HERMES_HOME/profiles/cloudforge/config.yaml`):
```yaml
telegram:
  allowed_chats: '-1001234567890'
  extra:
    rich_messages: true
  reactions: true
  token: <CLOUDFORGE_BOT_TOKEN>
```

### 4. Restart Gateways
```bash
hermes gateway restart                                    # default
hermes gateway restart --profile hermes-trading            # trading
hermes gateway restart --profile cloudforge                # cloudforge
```

### 5. Update shared-notes.md Telegram Bot Registry

```
## Telegram Bot Registry

| Bot | Agent | Handle | Group | Status |
|-----|-------|--------|-------|--------|
| @HermesCLI_bot | hermes (default) | @hermes | Hermes HQ | ✅ |
| @Hermetrading_bot | hermes-trading | @trading | Hermes HQ | ✅ |
| @HermesCloudforge_bot | cloudforge | @cloudforge | Hermes HQ | ✅ |
```

## @Mention Convention

All agents listen for their handle in the shared group:

- **@hermes** — System administration, config changes, health checks, orchestrator tasks
- **@trading** — Market data queries, trade status, scanner triggers, portfolio checks
- **@cloudforge** — Deployment requests, GitHub operations, cron infrastructure

When an agent sees its @mention, it should:
1. Respond in the group (the gateway routes by bot token)
2. Log the interaction to shared-notes.md if it changed system state

## Cross-Agent Activity Broadcast

After completing significant work (5+ tool calls, config changes, cron updates), each agent should:
1. Write to `shared-notes.md` with `[agent-name]` tag
2. Post a brief summary to the Telegram group

This keeps the broadcast immediate (Telegram) AND persistent (shared-notes.md).

## Verification Checklist

- [ ] All 3 bots online in the group (check via `/start` or send test message)
- [ ] @mention routing works (send `@hermes test` → CLI bot responds)
- [ ] All 3 profiles have `skills.external_dirs` set
- [ ] All 3 profiles share the same `shared/universal/` files
- [ ] Each profile can be deployed independently (no single point of failure)