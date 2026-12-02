# Shared/Universal/ Canonical Files Pattern (2026-06-27)

When multiple Hermes profiles share the same machine, bootstrap and communication
files tend to diverge (each profile has its own copy). The `shared/universal/`
pattern solves this by establishing a single canonical source.

## Problem

Each Hermes profile (`default`, `hermes-trading`, `cloudforge`, etc.) has its own:
- `config.yaml`
- `state.db`
- `skills/` directory
- `shared-notes.md` (cross-agent message bus)
- `context-notes.md` (system state snapshot)
- `prefill_boot.md` (bootstrap contract)

Over time, profile-level copies of shared-notes.md and context-notes.md become
stale or contradictory. Agents reading different copies get different pictures
of system state.

## Solution

### 1. Create shared/universal/ directory
```bash
mkdir -p $HERMES_HOME/shared/universal
cp $HERMES_HOME/shared-notes.md $HERMES_HOME/shared/universal/shared-notes.md
cp $HERMES_HOME/context-notes.md $HERMES_HOME/shared/universal/context-notes.md
# Create canonical prefill_boot.md under shared/universal/
```

### 2. Annotate root copies as redirects
```markdown
> **Canonical location**: shared/universal/shared-notes.md (root file is a redirect)
```

This signals to agents that the root file is not authoritative.

### 3. Wire prefill_boot.md to reference canonical path
```markdown
## 0a. Load Universal Files — Cross-Agent Communication

Before any work:
1. Read `shared/universal/shared-notes.md`
2. Read `shared/universal/context-notes.md`
3. Read `agents/<your-agent-name>/personal.md`
4. Read `agents/<other-agents>/personal.md`
```

### 4. Sync profile-level copies (optional but recommended)
```bash
cp $HERMES_HOME/shared/universal/shared-notes.md $HERMES_HOME/profiles/hermes-trading/shared-notes.md
cp $HERMES_HOME/shared/universal/context-notes.md $HERMES_HOME/profiles/cloudforge/context-notes.md
```

## File Map

| File | Canonical Path | Purpose |
|------|---------------|---------|
| shared-notes.md | shared/universal/shared-notes.md | Cross-agent message bus |
| context-notes.md | shared/universal/context-notes.md | Fast system state snapshot |
| prefill_boot.md | shared/universal/prefill_boot.md | Bootstrap contract (this file) |

## When to Update

Update the canonical files (under shared/universal/) after any session where:
- Config files changed
- Cron jobs were created/modified
- Services were started/stopped
- Infrastructure state changed significantly

Then sync to profile-level copies as needed.

## Verification

```bash
# Canonical files exist
ls -la $HERMES_HOME/shared/universal/
# Should show: shared-notes.md, context-notes.md, prefill_boot.md

# Root files reference canonical location
grep "canonical location" $HERMES_HOME/shared-notes.md  # must match
grep "shared/universal" $HERMES_HOME/context-notes.md  # optional but recommended
```