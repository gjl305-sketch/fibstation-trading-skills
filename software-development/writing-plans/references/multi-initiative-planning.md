# Multi-Initiative Planning Pattern

## When to Use

When the user asks for a plan covering **multiple independent projects or initiatives** (e.g., "1 through 4, plus 5"). The standard single-feature plan structure doesn't scale.

## Pattern Overview

Instead of one linear Task list, produce a single document with:
1. **Architecture Audit** — current state catalog before planning
2. **Separate 📋 Plans** — each initiative gets its own Plan section with independent tasks
3. **Dependency Map** — which plans must come before others
4. **Execution Order** — recommended sequence

## Step 1: Architecture Audit First

Before writing ANY tasks, explore the codebase to understand current state. This is critical for multi-initiative plans because initiatives may overlap.

```bash
# Catalog profiles
ls $HERMES_HOME/profiles/

# Check skill sync
diff <(ls $HERMES_HOME/skills/) <(ls $HERMES_HOME/profiles/*/skills/)

# Read all personal.md files
cat $HERMES_HOME/agents/*/personal.md

# Check shared files
ls $HERMES_HOME/shared-notes.md $HERMES_HOME/context-notes.md

# Check Telegram config per profile
grep -n "telegram\|TELEGRAM" $HERMES_HOME/profiles/*/config.yaml

# Current state summary (table)
echo "| Component | default | trading | cloudforge |"
```

Present findings as a **Current Architecture Audit** table at the top of the plan so the implementer sees the gaps immediately.

## Step 2: Plan Document Structure

```markdown
# [Project Name] — Multi-Initiative Implementation Plan

<!-- Standard header with Goal, Architecture, Tech Stack -->

---

## Current Architecture Audit (Before)

| Component | Profile A | Profile B | Profile C |
|-----------|-----------|-----------|-----------|
| Telegram bot | ❌ | ✅ | ❌ |
| Skills synced | ✅ | ❌ | ❌ |
| ... | ... | ... | ... |

---

## 📋 Plan 5: [Name — Foundation Plan]

**Goal:** One sentence

(Standard task structure: Task 5.1, 5.2, etc.)

---

## 📋 Plan 4: [Name — Second Foundation Plan]

**Goal:** One sentence

(Tasks 4.1, 4.2, etc.)

---

## 📋 Plan 1: [Name — Parallel Plan A]

## 📋 Plan 2: [Name — Parallel Plan B]  
## 📋 Plan 3: [Name — Parallel Plan C]

---

## Dependencies & Execution Order

```
Plan 5 (Foundation) ← DO FIRST
    ↓
Plan 4 (Infrastructure) ← DO SECOND
    ↓
Plans 1, 2, 3 ← DO IN PARALLEL (independent)
```

```

## Task Numbering Convention

Use compound task numbers to make dependencies clear:

| Wrong | Right |
|-------|-------|
| Task 1, Task 2, ... (no grouping) | Task 5.1, Task 5.2 (Plan 5 tasks) |
| Sequential numbers across initiatives | Task 4.1, Task 1.1, Task 2.1 (grouped by plan) |

## Verification

After writing:
- [ ] Each plan section has its own Goal statement
- [ ] Task numbers are prefixed by plan number (e.g. 5.1, 5.2)
- [ ] Architecture audit table is at the top
- [ ] Dependency map shows which plans are sequential vs parallel
- [ ] Plan saved to `docs/plans/YYYY-MM-DD-project-name.md`

## Session-Specific Patterns (2026-06-28)

### Memory/Log Policy Clarification
User corrected: Memory policy applies to `agents/<name>/personal.md` and `shared-notes.md` files ONLY — NOT Honcho/Ruflo. Always clarify scope before implementing retention policies.

### Cron Simplification Pattern
User prefers: Reduce cron jobs; each scan cron delivers to `origin,telegram:<bot_chat_id>` (user DM + bot). Don't enable missing jobs — disable redundant ones.

### Telegram Bot Config
User handles @BotFather separately. Avoid modifying Telegram token configs in profile YAML — known config file issues. Mark as deferred.

### Headroom Provider Fix
`model.provider: openai-api` (not `openai`) for Headroom proxy routing. This is a common pitfall.