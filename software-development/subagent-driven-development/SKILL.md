---
name: subagent-driven-development
description: "Execute plans via delegate_task subagents (2-stage review)."
version: 1.2.0
author: Hermes Agent (adapted from obra/superpowers)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [delegation, subagent, implementation, workflow, parallel]
    related_skills: [writing-plans, requesting-code-review, test-driven-development]
---

# Subagent-Driven Development

## Overview

Execute implementation plans by dispatching fresh subagents per task with systematic two-stage review.

**Core principle:** Fresh subagent per task + two-stage review (spec then quality) = high quality, fast iteration.

## When to Use

Use this skill when:
- You have an implementation plan (from writing-plans skill or user requirements)
- Tasks are mostly independent
- Quality and spec compliance are important
- You want automated review between tasks

**vs. manual execution:**
- Fresh context per task (no confusion from accumulated state)
- Automated review process catches issues early
- Consistent quality checks across all tasks
- Subagents can ask questions before starting work

## The Process

### 1. Read and Parse Plan

Read the plan file. Extract ALL tasks with their full text and context upfront. Create a todo list:

```python
# Read the plan
read_file("docs/plans/feature-plan.md")

# Create todo list with all tasks
todo([
    {"id": "task-1", "content": "Create User model with email field", "status": "pending"},
    {"id": "task-2", "content": "Add password hashing utility", "status": "pending"},
    {"id": "task-3", "content": "Create login endpoint", "status": "pending"},
])
```

**Key:** Read the plan ONCE. Extract everything. Don't make subagents read the plan file — provide the full task text directly in context.

### 2. Per-Task Workflow

For EACH task in the plan:

#### Step 1: Dispatch Implementer Subagent

Use `delegate_task` with complete context:

```python
delegate_task(
    goal="Implement Task 1: Create User model with email and password_hash fields",
    context="""
    TASK FROM PLAN:
    - Create: src/models/user.py
    - Add User class with email (str) and password_hash (str) fields
    - Use bcrypt for password hashing
    - Include __repr__ for debugging

    FOLLOW TDD:
    1. Write failing test in tests/models/test_user.py
    2. Run: pytest tests/models/test_user.py -v (verify FAIL)
    3. Write minimal implementation
    4. Run: pytest tests/models/test_user.py -v (verify PASS)
    5. Run: pytest tests/ -q (verify no regressions)
    6. Commit: git add -A && git commit -m "feat: add User model with password hashing"

    PROJECT CONTEXT:
    - Python 3.11, Flask app in src/app.py
    - Existing models in src/models/
    - Tests use pytest, run from project root
    - bcrypt already in requirements.txt
    """,
    toolsets=['terminal', 'file']
)
```

#### Step 2: Dispatch Spec Compliance Reviewer

After the implementer completes, verify against the original spec. If spec issues found: Fix gaps, then re-run spec review. Continue only when spec-compliant.

#### Step 3: Dispatch Code Quality Reviewer

After spec compliance passes. If quality issues found: Fix issues, re-review. Continue only when approved.

#### Step 4: Mark Complete

```python
todo([{"id": "task-1", "content": "Create User model with email field", "status": "completed"}], merge=True)
```

### 3. Final Review & Verify

After ALL tasks complete: dispatch integration reviewer, run full test suite, verify and commit.

## Scaling to Large Multi-File Builds

When a plan involves writing many files across multiple subsystems (e.g., a full project scaffold), adapt the process:

### Parallel Workstreams, Not Serial Tasks

Group files into **independent workstreams** and dispatch one subagent per workstream — NOT one subagent per file. Three focused parallel subagents outperform ten serial subagents.

**Good grouping pattern:**
| Subagent | Responsibility | Files |
|----------|---------------|--------|
| A | API backend services | broker integrations, analytics engine, routes |
| B | Frontend state | all Zustand stores |
| C | Frontend UI + config | all .tsx components, tailwind, vite, index.html |

**File ownership rule:** Each subagent gets an explicit list of files to write. No two subagents write to the same file. When subagents target sibling directories simultaneously, they may overwrite each other — avoid by giving each subagent a **distinct directory tree**, or write remaining files sequentially after parallel subagents finish.

### delegate_task Argument Size Limit

`delegate_task` has a hard ~8K token argument limit. A single call with 10+ file goals + full code will silently time-out (the action never executes — no error is shown).

**Mitigation — keep each call focused:**
- **Max 4-6 file goals per subagent.** If you need more, split into multiple parallel calls.
- Put the file list in `goal`, put complete code inline in `context`.
- When a large spec exceeds the limit, split into multiple parallel `delegate_task` calls, each handling a slice.
- **When in doubt, write the largest/riskiest files yourself directly** using `write_file` — then dispatch subagents for the remainder.

### Subagent Timeout Patterns

Network-heavy subagents (npm installs, package downloads) frequently hit the 600s timeout. Pure file-writing subagents are fast and reliable.

**When a subagent times out:**
1. Check which files it DID write — they're often partially complete even on timeout.
2. Write the missing files yourself or dispatch a smaller retry subagent (3-4 files max).
3. **Never retry the exact same large task** — break it into smaller pieces first.
4. Files that consistently timeout: write them directly from the orchestrator session.

### Fork Long-Running Compute to Background Processes

For compute-heavy tasks that take minutes (backtests, heavy data processing, ML training), don't block the subagent's 600s timeout. Instead:

1. **Write the compute script** as a regular file via a subagent
2. **Launch it in a background process** from the orchestrator session: `terminal(command="python3 scripts/long_task.py", background=True, notify_on_complete=True)`
3. **Continue dispatching other tasks** while compute runs
4. **Process results** when the background process notifies completion

This pattern avoids subagent timeout issues for network-heavy or CPU-bound work. The orchestrator stays productive rather than waiting for compute.

### Skip Review for Greenfield Scaffolds

For initial project scaffolding (no existing code to integrate against), the two-stage review per task is overkill. Instead:
1. Dispatch parallel subagents to write files
2. After ALL complete: run `npx tsc --noEmit` to catch compile errors
3. `grep` for TODO stubs and fill any gaps manually
4. Fix issues directly rather than dispatching review subagents

**Reserve full two-stage review** for incremental changes against existing codebases where regressions are possible.

## Red Flags — Never Do These

- Start implementation without a plan
- Skip reviews (spec compliance OR code quality)
- Proceed with unfixed critical/important issues
- Dispatch multiple implementation subagents for tasks that touch the same files
- Make subagent read the plan file (provide full text in context instead)
- Skip scene-setting context
- **Exceed ~8K tokens in a single delegate_task call** (will silently timeout)
- **Dispatch network-heavy subagents** (npm install, package download) without generous timeout tolerance
- Ignore subagent questions
- Accept "close enough" on spec compliance
- Start code quality review before spec compliance is PASS
- Move to next task while either review has open issues

## Task Granularity

**Each task = 2-5 minutes of focused work.**

**Too big:** "Implement user authentication system"
**Right size:** "Create User model with email and password fields"

## Handling Issues

### If Subagent Asks Questions
Answer clearly and completely. Provide additional context if needed. Don't rush them into implementation.

### If Reviewer Finds Issues
Implementer subagent (or a new one) fixes them. Reviewer reviews again. Repeat until approved.

### If Subagent Fails a Task
Dispatch a new fix subagent with specific instructions about what went wrong. Don't try to fix manually in the controller session.

## Efficiency Notes

**Why fresh subagent per task:**
- Prevents context pollution from accumulated state
- Each subagent gets clean, focused context
- No confusion from prior tasks' code or reasoning

**Why two-stage review:**
- Spec review catches under/over-building early
- Quality review ensures the implementation is well-built
- Catches issues before they compound across tasks

**Cost trade-off:**
- More subagent invocations (implementer + 2 reviewers per task)
- But catches issues early (cheaper than debugging compounded problems later)

## Integration With Other Skills

### With writing-plans
This skill EXECUTES plans created by the writing-plans skill.

### With test-driven-development
Implementer subagents should follow TDD. Include TDD instructions in every implementer context.

### With systematic-debugging
If a subagent encounters bugs: follow systematic-debugging, find root cause, write regression test, resume.

## Remember

```
Fresh subagent per task
Two-stage review every time
Spec compliance FIRST
Code quality SECOND
Max 4-6 files per delegate_task call
Distinct directory ownership per parallel subagent
Never skip reviews for incremental changes
Catch issues early
```

**Quality is not an accident. It's the result of systematic process.**

## Further reading (load when relevant)

When the orchestration involves significant context usage, long review loops, or complex validation checkpoints, load these references for the specific discipline:

- **`references/context-budget-discipline.md`** — Four-tier context degradation model (PEAK / GOOD / DEGRADING / POOR), read-depth rules that scale with context window size, and early warning signs of silent degradation.
- **`references/gates-taxonomy.md`** — The four canonical gate types (Pre-flight, Revision, Escalation, Abort) with behavior, recovery, and examples.