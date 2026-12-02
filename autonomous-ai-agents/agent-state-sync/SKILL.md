---
name: agent-state-sync
description: "Synchronize agent identity, role, tasks, and state across personal.md, SOUL.md, and shared-notes.md."
version: 1.0.0
author: Hermes Agent
platforms: [linux, macos, windows]
---

# Agent State Sync

This skill enforces the "every session start, edit, and turn end" state update policy.

## Responsibility
Every turn, you MUST:
1. Update `agents/<agent-name>/personal.md` with:
   - Current status, active tasks, session-end state.
   - Any changes to responsibilities or known issues.
2. Update `shared-notes.md` with:
   - Summary of work done this turn (tagged with `[agent-name]`).
   - Critical updates for other agents.
3. Timestamp all updates (YYYY-MM-DD HH:MM CT).

## Trigger
- Boot: Mandatory.
- End-of-turn: If you performed a file edit, tool call, or task status change, update `personal.md` and `shared-notes.md` before finalizing.

## Implementation
```python
def sync_state(agent_name, status, summary):
    # 1. Update personal.md
    # 2. Update shared-notes.md
    pass
```

## Scope Clarification (2026-06-28)
**Applies ONLY to:**
- `agents/<name>/personal.md` (per-agent identity + session state)
- `shared-notes.md` (cross-agent message bus)

**Does NOT apply to:**
- Honcho memory (cross-session, managed by deriver)
- Ruflo AgentDB (tiered memory, managed by consolidation)
- Any other persistence layer

## Pitfalls
- Don't confuse personal.md (agent identity + session log) with Honcho/Ruflo (long-term semantic memory).
- Don't skip the timestamp — it's the only way to reconstruct session order.
