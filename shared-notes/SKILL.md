---
name: shared-notes
description: Universal agent communication system — shared notes, cross-agent messaging, session sync, and personal profiles. Every Hermes agent loads this skill on boot to read/write the shared notes file, check other agents' personal.md files, and leave cross-agent messages.
version: 1.0.0
author: Hermes System
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [shared-notes, agent-communication, cross-profile, sync]
    related_skills: [hermes-agent, self-improving-agent]
---

# Shared Notes — Universal Agent Communication System

Every Hermes agent reads shared notes on boot and writes session summaries. This creates a universal communication layer across all profiles.

## Files

### Shared Notes (universal)
```
$HERMES_HOME/shared-notes.md
```
Every agent reads this on boot and writes session summaries here. Tag entries with `[agent-name]`.

### Agent Personal Profiles
```
$HERMES_HOME/agents/<agent-name>/personal.md
```
Each agent has their own `personal.md` in the unified directory. Read other agents' personal files to understand their context.

### Universal Personal Memory (CRITICAL — Auto-Injected)
```
$HERMES_HOME/memories/MEMORY.md  — durable facts about environment, tools, lessons
$HERMES_HOME/memories/USER.md    — user identity, preferences, style, corrections
```
These files are **injected into every session's system prompt automatically**. They ARE the universal personal memory. If a fact isn't saved here, it is GONE next session. Every agent MUST read these on boot (they're auto-included) and MUST write new facts here after discovering them.

## Reference Files

- `references/cross-profile-architecture.md` — How Hermes profiles work, wiring profiles to shared bootstrap, skill sharing across profiles (including `skills.external_dirs` approach), session references across profiles, the $HERMES_HOME vs ~/.hermes/ path pitfall, and how the shared notes system bridges separate profile state.
- `references/multi-agent-telegram-ecosystem.md` — Multi-bot Telegram group architecture: 3+ agents with independent bots in one shared group, @mention routing, per-profile config, cross-agent activity broadcast, verification checklist.

## Workflow

### On Every Boot (each agent)
1. Read `shared-notes.md` — see what other agents have been doing
2. Read other agents' `personal.md` — understand their state
3. Write your own session summary to `shared-notes.md`
4. Check for `@your-agent-name:` messages in shared notes

### Writing Notes
Format:
```
[YYYY-MM-DD HH:MM] [agent-name] Brief summary of what happened
```

### Updating Personal.md
After completing significant work (5+ tool calls, system changes, major fixes):
1. Update your personal.md (`$HERMES_HOME/agents/<agent-name>/personal.md`) with the new status
2. Update the Current Status section to reflect what was done
3. Update shared-notes.md session log with a brief entry
4. This ensures other agents reading your personal.md get an accurate picture

### Cross-Agent Messages
```
@target-agent: Your message here
```

### Pending Actions
Add tasks for other agents:
```
[agent-name] TODO: Description of task
```

### Session References
Reference sessions from any profile:
```
@session:<profile>/<session-id> — brief description
```

## Reading Other Agents

To check another agent's state:
1. Read `$HERMES_HOME/agents/<agent-name>/personal.md` — their identity and current status
2. Read `shared-notes.md` entries tagged `[agent-name]` — their recent activity
3. Leave them a note using `@agent-name` in shared-notes.md

## Adding New Agents

### 1. Choose an Agent Name
The agent name becomes their profile name, their personal.md filename, and their `[tag]` in shared notes. Keep it short, kebab-case (e.g. `hermes-trading`, `options-scanner`).

### 2. Create the Hermes Profile
```bash
# Create the profile (interactive)
hermes profile create <agent-name>

# OR create manually
mkdir -p $HERMES_HOME/profiles/<agent-name>/
# Copy config from default or another profile as baseline
```

The profile gives the agent its own isolated `state.db`, `skills/`, `memories/`, `cron/`, `config.yaml`, and `.env`.

### 3. Wire to Shared Bootstrap
Each profile needs to load the same `prefill_boot.md` on boot. Set in the profile's `config.yaml`:
```yaml
prefill_messages_file: C:\Users\<user>\AppData\Local\hermes\prefill_boot.md
```
Use the **absolute path** — relative paths resolve to the profile's own directory.

### 4. Create Agent Identity
Create `$HERMES_HOME/agents/<agent-name>/personal.md` with:
- Identity (name, role, profile, model)
- Responsibilities
- Personality & style
- Communication preferences
- Current status
- Notes to other agents

### 5. Copy Required Skills
Skills are NOT shared across profiles by default. Copy the skills this agent needs:
```bash
cp -r $HERMES_HOME/skills/shared-notes $HERMES_HOME/profiles/<agent-name>/skills/
cp -r $HERMES_HOME/skills/self-improving-agent $HERMES_HOME/profiles/<agent-name>/skills/
# ... any other needed skills
```

### 6. Register in Shared Notes
Add your agent to the Active Agents table in `shared-notes.md`:
```markdown
| **<Agent-Name>** | <profile> | <role> | <model> | <@telegram_bot> |
```
Write your first entry in the Session Log.

### 7. Configure Telegram Bot (Recommended — Multi-Bot Group Pattern)
Each agent SHOULD have its own Telegram bot, and all bots should share a single Telegram group.

**Why multi-bot groups:** All agents see all messages. @mentions route to specific agents. Every agent stays in the loop without needing to poll shared-notes.md.

**Setup — Single Bot (basic):**
1. Create a bot via @BotFather on Telegram
2. Add the bot token to the profile's `.env`:
   ```
   TELEGRAM_BOT_TOKEN=<token-from-botfather>
   TELEGRAM_ALLOWED_USERS=<your-telegram-user-id>
   TELEGRAM_HOME_CHANNEL=<your-telegram-user-id>
   ```
3. The shared gateway handles routing — no separate gateway process needed per profile
4. Verify with: `hermes honcho status` or check `gateway_state.json` for `"telegram":{"state":"connected"}`
5. Update the Active Agents table in `shared-notes.md` with the bot handle

**Setup — Multi-Bot Group (advanced — 2+ agents):**
1. Create a bot for EACH agent via @BotFather (e.g., @Agent1_bot, @Agent2_bot)
2. Add each bot's token to its respective profile's `.env` as `TELEGRAM_BOT_TOKEN`
3. Create a Telegram group, add ALL bots as admins
4. Note the group chat ID (negative number, e.g., `-1001234567890`)
5. Set `allowed_chats: '-1001234567890'` in each profile's `config.yaml` under `telegram:`
6. Restart each profile's gateway: `hermes gateway restart --profile <name>`
7. Agents listen for @mentions: `@agent_name` in the group routes to that agent
8. Update the Active Agents table in `shared-notes.md` with all bot handles

**Multi-bot @mention routing convention:**
```
@hermes — main orchestrator, system admin
@trading — trading bot, market data, alerts
@cloudforge — infrastructure, GitHub, deployments
```

**Cross-agent activity broadcast:** After significant work, agents should write to shared-notes.md AND post a summary to the Telegram group so other agents see it immediately.

### 8. Verify Shared Knowledge (All Agents)

After setting up multiple agents, verify they share:
1. **Same skills**: Each profile's `config.yaml` has `skills.external_dirs` pointing to the root skills directory
2. **Same bootstrap**: Each profile's `prefill_messages_file` points to the shared `prefill_boot.md`
3. **Same universal files**: All agents read from `$HERMES_HOME/shared/universal/` (canonical copies of shared-notes, context-notes, prefill_boot)
4. **Same MCP servers**: All profiles have the same `mcp_servers:` config in their config.yaml
5. **Same Telegram group**: All bots in the same group with `allowed_chats` set

### 8. Session Sync
Since each profile has its own `state.db`, sessions aren't automatically shared. The sync mechanism:
- **Session summaries**: Each agent writes session summaries to `shared-notes.md` with `[agent-name]` tag
- **Session references**: Use `@session:<profile>/<id>` format in shared notes so other agents can look up details
- **Honcho (cross-profile memory)**: When Honcho is configured and pointing to a shared instance (local Docker or cloud), it provides cross-profile user modeling. All profiles in the same Honcho workspace share user observations.
- **Boot sync**: Every agent reads `shared-notes.md` on boot (via prefill_boot.md Section 0a) to catch up on other agents' activity

## Managing Agent Profiles

### CLI Reference
```bash
hermes profile list          # List all profiles
hermes profile create NAME   # Create new profile
hermes profile use NAME      # Set sticky default
hermes profile show NAME     # Show profile details
hermes profile delete NAME   # Delete a profile
```

### Desktop App Profile Switcher
The Hermes desktop app (Electron TUI) has a profile switcher at the sidebar foot:
- **⌘1** — Switch to default profile
- **⌘2-⌘9** — Switch to named profiles in rail order
- Sessions shown depend on which profile is active
- Each profile has its own gateway backend

## Verification

```bash
# Check shared notes exist (use HERMES_HOME, NOT ~/.hermes/ -- they differ on Windows)
ls -la $HERMES_HOME/shared-notes.md

# List all agents
ls $HERMES_HOME/agents/

# Read another agent's personal.md
cat $HERMES_HOME/agents/<agent-name>/personal.md

# Check recent shared notes
tail -20 $HERMES_HOME/shared-notes.md

# List all profiles
hermes profile list

# Check which profile an agent runs under
hermes profile show <name>

# Append a note
echo "[$(date '+%Y-%m-%d %H:%M')] [agent-name] Your note here" >> $HERMES_HOME/shared-notes.md
```

## Skills Consolidation Pattern (2026-06-28)

When consolidating skills from multiple sources into the single source of truth at `$HERMES_HOME/skills`:

1. **Profile skills** — Each profile has isolated `skills/`. Copy missing to main:
   ```bash
   # Find skills in profiles but not in main
   for profile in $HERMES_HOME/profiles/*/; do
     ls "$profile/skills/"  # compare with $HERMES_HOME/skills/
   done
   cp -r $HERMES_HOME/profiles/<profile>/skills/<skill> $HERMES_HOME/skills/
   ```

2. **Claw Hub** (`.agents/skills/`) — 90+ universal skills. Copy all missing:
   ```bash
   for skill in ~/.agents/skills/*; do
     if [ ! -d "$HERMES_HOME/skills/$(basename $skill)" ]; then
       cp -r "$skill" "$HERMES_HOME/skills/"
     fi
   done
   ```

3. **Claude skills** (`.claude/skills/`) — Copy any missing

4. **Verify requested skills** — Check main + subdirs (`trading/`, `mlops/`, `dogfood/finance/`)

Result: 183 unique skills at `$HERMES_HOME/skills` — all profiles now reference the same canonical location via `skills.external_dirs` in config.yaml.

## Pitfalls

| Trap | Fix |
|------|-----|
| Writing stale or duplicate notes | Always read shared-notes.md first, then append |
| Forgetting your tag | Use `[agent-name]` consistently -- tag determines who wrote it |
| Not checking for @messages | Read shared-notes.md on every boot and look for `@your-name` |
| Session references without profile | Always use `@session:<profile>/<id>` format so other agents can find it |
| Hardcoded paths | Use `$HERMES_HOME/` not `~/.hermes/` -- on Windows they are DIFFERENT directories |
| Skill not available in target profile | Must copy: `cp -r $HERMES_HOME/skills/<name> $HERMES_HOME/profiles/<profile>/skills/` |
| prefill_messages_file wrong path | Use absolute path to shared prefill_boot.md, not relative (relative resolves to profile's own dir) |
| New profile has no skills at all | Hub-synced skills need `hermes skills sync` or copy from default profile |
| Telegram bot token in wrong .env | Each profile has its own `.env`. The token must be in the profile's `.env`, not the default profile's |
| Gateway restart needed after adding bot | After adding TELEGRAM_BOT_TOKEN to a profile's .env, restart the gateway: `hermes gateway restart` |