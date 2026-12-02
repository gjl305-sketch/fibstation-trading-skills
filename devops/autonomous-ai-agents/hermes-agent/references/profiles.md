---
name: hermes-profiles
description: Hermes profile architecture — profile isolation, desktop/CLI sync, state separation (state.db, memory, skills, cron, config per profile), profile switcher, and common pitfalls. Use when diagnosing sync issues between desktop app and CLI, checking which profile is active, understanding why sessions/memory/skills differ between interfaces, or managing multi-profile setups.
version: 1.0.0
author: Agent (germi)
license: MIT
platforms: [windows, macos, linux]
metadata:
  hermes:
    tags: [hermes, profiles, multi-profile, architecture, desktop, cli, sync, isolation]
---

# Hermes Profiles

Hermes supports **named profiles** — fully independent instances running under a single `HERMES_HOME`. Each profile has its own complete state, isolated from all others.

## Architecture: What a Profile Owns

Every profile is a **self-contained Hermes instance** under `~/.hermes/profiles/<name>/`:

| Artifact | Path | Isolated? |
|----------|------|-----------|
| Session database | `state.db` (SQLite + FTS5) | YES — completely separate session history |
| Memory | `memories/MEMORY.md`, `memories/USER.md` | YES — different facts, different learning |
| Skills | `skills/` | YES — different installed skills |
| Cron jobs | `cron/` | YES — different scheduled tasks |
| Config | `config.yaml` | YES — different model, provider, memory limits |
| Environment | `.env` | YES — different API keys, tokens |
| Auth | `auth.json` | YES — different OAuth tokens |
| Gateway state | `gateway_state.json` | YES — different messaging connections |
| Channel directory | `channel_directory.json` | YES — different platform routing |
| Saved sessions | `sessions/` | YES — different session exports |

The **default profile** lives directly at `~/.hermes/` (no subdirectory). Named profiles live under `~/.hermes/profiles/<name>/`.

**Key consequence**: switching profiles means switching to a completely different Hermes. Sessions created in one profile are invisible in another. Memory saved in one is not available in another. Cron jobs scheduled in one don't run in the other. Skills installed in one aren't loaded by the other.

## Desktop App Profile Switcher

The Hermes desktop app (Electron-based TUI) has a **profile rail** at the bottom of the sidebar:

- **Default profile** (⌘1) — the home icon, uses `~/.hermes/`
- **Named profiles** — shown as colored squares in the rail, e.g. `hermes-trading`
- **"All" mode** — shows sessions from all profiles mixed together

The desktop app's default is `'default'` — same as the CLI. But if you click a named profile in the rail, the desktop switches to that profile's proxy gateway, which loads that profile's state.

### Visual Indicators

- Active profile name shown in the sidebar header
- Each named profile has a distinct color (profile rail)
- Session rows are tagged with their source profile

## Checking Which Profile Is Active

### In the Desktop App

Look at the profile rail at the bottom of the sidebar. The highlighted square is the active profile. Alternatively, there's a profile indicator in the sidebar header.

### In the CLI

```bash
hermes status              # Shows active profile
hermes profile list        # Lists all profiles, marks active with *
```

### Programmatically

The `$activeProfile` store in the desktop app defaults to `'default'`. The gateway proxy tracks the active profile per window. Sessions are tagged with their source profile field.

## CLI Commands

```bash
hermes profile list              # List all profiles
hermes profile create NAME       # Create new profile
hermes profile create NAME --clone  # Clone from default
hermes profile use NAME          # Set sticky default
hermes profile delete NAME       # Delete a profile
hermes profile show NAME         # Show profile details
hermes profile alias NAME        # Manage wrapper scripts
hermes profile rename A B        # Rename profile
hermes profile export NAME       # Export to tar.gz
hermes profile import FILE       # Import from archive
```

`hermes -p <name>` launches a session under a named profile.

## Why Desktop and CLI May Be Out of Sync

### Root Cause: Different Active Profiles

| Scenario | Desktop Profile | CLI Profile | Result |
|----------|----------------|-------------|--------|
| Both on default | `default` | `default` | Same state.db, same memory — IN SYNC |
| Desktop switched to named | `hermes-trading` | `default` | Completely different state — OUT OF SYNC |
| Different configs | `default` (model A) | `default` (model A) | Same settings — IN SYNC |
| Profile created on one side | `default` | `default` | Same — IN SYNC |

### Diagnostic Checklist

When desktop and CLI appear "out of sync":

1. **Check which profile each is using**
   - Desktop: look at the profile rail at the sidebar bottom
   - CLI: `hermes profile list` — the active one has `*`

2. **Compare state.db sizes** — if they're wildly different (e.g. 750MB vs 200KB), they're different profiles

3. **Compare config models** — different models suggest different profiles

4. **Check cron jobs** — `hermes cron list` shows profile-specific jobs

5. **Check memory** — use `honcho_profile` or read `memories/MEMORY.md` — empty results may mean you're querying the wrong profile's memory

### Fixing Sync

**To match profiles**, switch the desktop app to the same profile the CLI uses, or vice versa:

- **Desktop → switch to default**: Click the home icon in the profile rail (or ⌘1)
- **Desktop → switch to named**: Click the named profile's color square in the rail
- **CLI → switch profile**: `hermes -p <name>` to start a session under that profile, or `hermes profile use <name>` to change the sticky default

**There is no automatic sync between profiles.** Each profile is a fully independent Hermes instance. To move data between profiles:
- **Sessions**: Export from one, import to the other (no built-in cross-profile session sharing)
- **Memory**: Copy `memories/MEMORY.md` and `memories/USER.md` manually
- **Skills**: Re-install from hub, or copy skill files manually
- **Cron jobs**: Re-create with `cronjob action=create`
- **Config**: Copy relevant sections of `config.yaml`

## Common Traps

| Trap | Symptom | Fix |
|------|---------|-----|
| **Desktop on named profile, CLI on default** | CLI shows 23 cron jobs, desktop shows 0. Sessions don't appear in CLI. | Check which profile desktop is using. Switch to match. |
| **Profile created for trading, used for general chat** | Desktop has old trading sessions, no new ones. | Use the right profile for the right task, or switch to default for general work. |
| **Skills installed in one profile, expected in another** | `/skill` shows nothing installed. | Install skills in each profile separately, or copy the skill files. |
| **honcho_profile/honcho_search returns empty in CLI** | Memory exists in desktop profile's memory store but cloud Honcho has empty peer data. | Check which profile's Honcho instance you're querying. Cloud Honcho is shared per workspace, but profile memory files are per-profile. |
| **prefill_boot.md exists in one profile, missing in another** | Bootstrap contract doesn't run on one interface. | Create prefill_boot.md in each profile's home directory. |

## Testing Which Profile You're In

```bash
# Quick profile ID check
hermes profile list

# Compare state.db sizes
ls -lh ~/.hermes/state.db
ls -lh ~/.hermes/profiles/*/state.db

# Check cron jobs per profile
hermes cron list

# Check memory files
cat ~/.hermes/memories/MEMORY.md 2>/dev/null | head -5
cat ~/.hermes/profiles/*/memories/MEMORY.md 2>/dev/null | head -5
```

## References

- `references/session-2026-06-07-desktop-cli-sync.md` — reproduction session showing the profile mismatch discovery

## Related

- `hermes-agent` (bundled) — Hermes CLI reference, includes profile CLI commands in the CLI Reference section
- `self-improving-agent` — Common Traps section covers related Hermes configuration issues
