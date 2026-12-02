# Cross-Profile Hermes Architecture

This document explains how Hermes profiles work and how the universal agent communication system (shared-notes.md + personal.md + shared-notes skill) bridges them.

## How Hermes Profiles Work

Each Hermes profile is a completely independent Hermes instance with its own:

| Component | Per-Profile? | Default Location |
|-----------|-------------|-----------------|
| `state.db` | Yes | `$HERMES_HOME/` (default) or `$HERMES_HOME/profiles/<name>/` (named) |
| `skills/` | Yes | Separate directory per profile |
| `memories/` | Yes | MEMORY.md + USER.md files |
| `cron/` | Yes | Jobs only run under their profile |
| `config.yaml` | Yes | Independent model, memory limits, provider |
| `.env` | Yes | Independent secrets, bot tokens |
| `prefill_messages_file` | Yes | Can point to shared bootstrap |

Profiles are defined in `$HERMES_HOME/profiles/<name>/`. The "default" profile lives at `$HERMES_HOME/` directly.

## The Two Paths: $HERMES_HOME vs ~/.hermes

On Windows, `$HERMES_HOME` and `~/.hermes` are DIFFERENT directories:

- `$HERMES_HOME` = `C:\Users\<user>\AppData\Local\hermes` -- the REAL Hermes home
- `~/.hermes` = `C:\Users\<user>\.hermes` -- NOT the Hermes home

Files created at `~/.hermes/` are invisible to the running Hermes. **Always use $HERMES_HOME.**

## Wiring Profiles to Shared Bootstrap

Each profile's `config.yaml` has a `prefill_messages_file` setting. To make all profiles use the same bootstrap:

```yaml
# In profiles/<name>/config.yaml:
prefill_messages_file: C:\Users\<user>\AppData\Local\hermes\prefill_boot.md
# Use absolute path -- relative resolves to the profile's own directory
```

## Sharing Skills Across Profiles

Skills are NOT shared across profiles by default. A skill created in the default profile is invisible to other named profiles. There are two approaches:

### Approach A: `skills.external_dirs` (PREFERRED — single source of truth)
Set in each profile's `config.yaml`:
```yaml
skills:
  external_dirs:
    - C:\Users\<user>\AppData\Local\hermes\skills
```
This makes ALL root skills appear in the profile without copying. Changes to root skills propagate instantly. Verification: `hermes skills list` in the profile shows all root skills.

### Approach B: Manual copy (legacy — use when external_dirs doesn't work)
```bash
cp -r $HERMES_HOME/skills/<name> $HERMES_HOME/profiles/<profile>/skills/
```

### Sync script for existing profiles
When migrating from Approach B to A, sync any missing skills:
```bash
for profile in hermes-trading cloudforge; do
  root_skills=$(ls $HERMES_HOME/skills/)
  profile_skills=$(ls $HERMES_HOME/profiles/$profile/skills/ 2>/dev/null)
  for skill in $root_skills; do
    if [ ! -d "$HERMES_HOME/profiles/$profile/skills/$skill" ]; then
      cp -r "$HERMES_HOME/skills/$skill" "$HERMES_HOME/profiles/$profile/skills/"
    fi
  done
done
```

## Canonical Files Pattern (shared/universal/)

For multi-agent setups, create a single canonical location for universal files instead of maintaining separate copies per profile:

```
$HERMES_HOME/
  shared/
    universal/
      shared-notes.md       # Canonical cross-agent message board
      context-notes.md       # Canonical system state snapshot
      prefill_boot.md        # Canonical bootstrap contract
  shared-notes.md            # Root copy — may be a redirect to shared/universal/
  agents/                    # All agents' personal.md live here
    hermes/personal.md
    hermes-trading/personal.md
    cloudforge/personal.md
```

Each profile reads from `$HERMES_HOME/shared/universal/` on boot, not from its own profile directory. This ensures all agents see the same state.

## Unified Agents Directory

All agent identity files live in a single `$HERMES_HOME/agents/` directory:
- `hermes/personal.md` — Main CLI orchestrator
- `hermes-trading/personal.md` — Trading bot
- `cloudforge/personal.md` — Infrastructure/deployments

Every agent reads its own personal.md AND other agents' personal.md on boot to understand the full team context.

## The Universal Agent Communication System

```
$HERMES_HOME/
  shared-notes.md           # Cross-agent message board
  agents/
    <agent-name>/
      personal.md            # Per-agent identity & notes
  skills/shared-notes/       # The shared-notes skill (must be copied to each profile)
  prefill_boot.md            # Bootstrap -- Section 0a tells every agent to read shared notes
```

### How It Bridges Profiles

1. **shared-notes.md** -- Lives at $HERMES_HOME, accessible to ALL profiles (same filesystem)
2. **agents/<name>/personal.md** -- Per-agent identity, also accessible to all profiles
3. **shared-notes skill** -- Provides read/write workflows. Must be copied to each profile's skills/
4. **prefill_boot.md Section 0a** -- Every profile loads this on boot, which tells agents to read shared-notes.md

### Session References Across Profiles

Since each profile has its own state.db, sessions from one profile can't be directly queried from another. Use the `@session:<profile>/<id>` format in shared-notes.md:

```
See @session:hermes-trading/abc123 for the trading results
```

Other agents can read this with:

```
session_search(session_id="abc123", profile="hermes-trading")
```

## Adding a New Agent

```bash
# 1. Create profile (optional -- can use default)
mkdir -p $HERMES_HOME/profiles/<name>/
# Copy a baseline config.yaml

# 2. Create agent identity
mkdir -p $HERMES_HOME/agents/<name>/
# Create personal.md with identity, role, model, status

# 3. Wire bootstrap
# Edit config.yaml: set prefill_messages_file to absolute path of main prefill_boot.md

# 4. Copy shared-notes skill
cp -r $HERMES_HOME/skills/shared-notes $HERMES_HOME/profiles/<name>/skills/

# 5. Add to Active Agents table in shared-notes.md

# 6. Create Telegram bot (optional)
# Create via @BotFather, add TELEGRAM_BOT_TOKEN to profile's .env
```

## Desktop App Profile Switcher

The Hermes desktop app (Electron TUI) has a built-in profile switcher:
- **⌘1** -- Switch to default profile
- **⌘2-⌘9** -- Switch to named profiles in rail order
- Profile rail at sidebar foot shows all available profiles
- Sessions shown depend on which profile is active
- Gateway is per-profile: ensureGatewayForProfile() in use-gateway-boot.ts