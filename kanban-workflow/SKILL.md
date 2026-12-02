---
name: kanban-workflow
description: "Kanban multi-agent collaboration — orchestrator decomposition playbook, worker pitfalls and edge cases, task lifecycle, goal-mode cards, recovery. Use when playing the orchestrator role or when a dispatched kanban worker needs deeper guidance."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
category: devops
metadata:
  hermes:
    tags: [kanban, multi-agent, orchestration, collaboration, workflow]
    related_skills: []
---

# Kanban Workflow

Complete guide for Hermes Kanban multi-agent collaboration. Covers both the orchestrator role (decomposition + routing) and the worker role (execution + pitfalls).

> The **core worker lifecycle** (6 steps: orient → work → heartbeat → block/complete) is auto-injected into every kanban process via the `KANBAN_GUIDANCE` system-prompt block. This skill is the deeper playbook.

---

## Orchestrator Role

### Profiles Are User-Configured

Before fanning out, discover available profiles:

```bash
hermes profile list        # List all profiles
kanban_list(assignee="<name>")  # Sanity-check a single name
```

The dispatcher silently fails to spawn unknown assignee names.

### When to Use the Board

Create Kanban tasks when:
1. Multiple specialists are needed
2. The work should survive a crash or restart
3. The user might want to interject
4. Multiple subtasks can run in parallel
5. Review / iteration is expected
- **Bundled worktree / submodule exclusion**: `.worktrees/` (embedded dashboard) is ~500MB+ and carries bad mode bits (`archive/tar: unknown file mode ?rwxr-xr-x`). Always exclude `.worktrees/` in `.dockerignore` AND `.gitignore`; delete it from build context before deploy (`rm -rf .worktrees`). # ponytail: .worktrees embedded repo leaks runtime junk into deploy; delete before `fly deploy`.
- **Feature flags — fail-closed transport gate**: Every desk-server handshake must check `feature.desk_transport_http` (must be `"true"`). If `false`, return `503` with `"desk_transport_http disabled — fail-closed"` — no silent fallback to WebSocket. # ponytail: user said 'no websockets'; flag prevents accidental WS fallback after refactor drift.
- **Feature flags — always include in persistent state**: `feature.desk_transport_http`, `feature.allow_websocket_fallback`, `feature.central_enabled`, `feature.local_hermes_enabled`, `feature.sprite_hermes_enabled`, `fail_closed`, `correlation_id`. Record in `state/ui_flags.json` (not `.env`) and verify on every deploy.
- **No silent fallbacks in any transport**: If HTTPS POST to desk endpoint fails, retry with backoff; after max retries, `kanban_block` with explicit error. Never fall back to `ws://` or `wss://`. # ponytail: server→desk HTTPS only; `hermes_bridge` `wsEndpoint` must be replaced by `POST` payload.

6. **The audit trail matters**

If none apply — use `delegate_task` or answer directly.

### Anti-Temptation Rules

- **Do not execute the work yourself** — create a task for the right specialist
- **Split multi-lane requests** before creating cards
- **Run independent lanes in parallel** — no parent links between them
- **Never create dependent work as independent ready cards** — use `parents=[...]`
- **Decompose, route, and summarize** — that's the whole job

### Decomposition Playbook

1. **Understand the goal** — ask clarifying questions if ambiguous
2. **Sketch the task graph** — extract lanes, map to profiles, decide dependencies
3. **Create tasks and link** — parent cards first, capture IDs, include in child's `parents`
4. **Complete your own task** — if spawned as a task yourself
5. **Report back** — plain prose naming actual profiles used

### Common Patterns

- **Fan-out + fan-in**: N research cards → 1 synthesis card
- **Parallel implementation + validation**: implementer + explorer, reviewer depends on both
- **Pipeline with gates**: planner → implementer → reviewer (each gates on previous)
- **Human-in-the-loop**: `kanban_block()` to wait for input

---

## Worker Role

### Workspace Handling

| Kind | What it is | How to work |
|------|-----------|-------------|
| `scratch` | Fresh tmp dir | Read/write freely; GC'd on archive |
| `dir:<path>` | Shared persistent dir | Other runs read what you write |
| `worktree` | Git worktree | `git worktree add` if `.git` missing, commit here |

### Good Summary Shapes

**Coding task:**
```python
kanban_complete(
    summary="shipped rate limiter — token bucket, 14 tests pass",
    metadata={"changed_files": ["rate_limiter.py"], "tests_run": 14, "tests_passed": 14},
)
```

**Needs human review:**
```python
kanban_comment(body="review-required handoff:\n" + json.dumps({...}))
kanban_block(reason="review-required: needs eyes on user_id/IP fallback choice")
```

**Research task:**
```python
kanban_complete(
    summary="3 libraries reviewed; vLLM wins on throughput",
    metadata={"sources_read": 12, "recommendation": "vLLM"},
)
```

### Claiming Cards You Created

Only list IDs from successful `kanban_create` return values. Phantom IDs block completion.

### Block Reasons That Get Answered Fast

Bad: `"stuck"` — no context.
Good: one sentence naming the specific decision needed.

```python
kanban_block(reason="Rate limit key choice: IP (NAT-unsafe) or user_id (requires auth)?")
```

### Heartbeats

Good: `"epoch 12/50, loss 0.31"`, `"scanned 1.2M/2.4M rows"`
Bad: `"still working"`, empty notes, sub-second intervals.

### Retry Diagnostics

- `outcome: "timed_out"` → chunk the work or shorten
- `outcome: "crashed"` → reduce memory footprint
- `outcome: "spawn_failed"` → profile config issue, ask human via `kanban_block`
- `outcome: "blocked"` → check unblock comment in thread

### Do NOT

- Call `delegate_task` as substitute for `kanban_create`
- Call `clarify` — you're headless, use `kanban_block` instead
- Modify files outside `$HERMES_KANBAN_WORKSPACE`
- Complete a task you didn't finish — block it instead

---

## Goal-Mode Cards (Persistent Workers)

For open-ended cards where one turn rarely finishes:

```python
kanban_create(
    title="Translate the full docs site to French",
    body="Acceptance: every page translated, no English left.",
    assignee="<profile>",
    goal_mode=True,
    goal_max_turns=15,
)
```

Judge re-checks after each turn. Budget exhausted → blocked for review.

---

## Recovery

When a worker keeps crashing:
1. **Reclaim** — abort worker, reset task to `ready`
2. **Reassign** — switch to different profile
3. **Change profile model** — edit config, then reclaim to retry

---

## CLI Fallback

| Tool | CLI |
|------|-----|
| `kanban_show` | `hermes kanban show <id> --json` |
| `kanban_complete` | `hermes kanban complete <id> --summary "..."` |
| `kanban_block` | `hermes kanban block <id> "reason"` |
| `kanban_create` | `hermes kanban create "title" --assignee <profile>` |

---

## Common Pitfalls

1. **Inventing profile names** — dispatcher silently drops unknown assignees
2. **Bundling independent lanes** — create separate cards for separate outcomes
3. **Over-linking from wording** — "finally check X" may still be parallel
4. **Forgetting dependency links** — use `parents=[...]` for sequential work
5. **Reassignment vs new task** — reviewer blocks → create NEW task, don't re-run
6. **CLI `=` syntax** — `--body="text"` works, `--body "text"` may fail on Java CLI parser
7. **Task state changes between dispatch and startup** — always `kanban_show` first
