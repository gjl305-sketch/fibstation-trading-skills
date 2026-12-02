---
name: replaceable-intelligence-clients
description: Use when decoupling optional AI clients from infrastructure.
---

# Replaceable Intelligence Clients

Make optional AI clients (assistants, research, routers) killable/restartable
while market ingestion, bridge, packets, UI, risk protection, and supervision
survive. Infrastructure owns lifecycle; clients consume stable interfaces.

## Procedure

1. Inspect before assuming: read the server entrypoint, bridge hub, supervisor
   scripts, and provider call sites. Trace process parent chain and imports.
2. Check `git diff` and branch state before editing docs in a dirty worktree;
   stage only task-owned files, never logs, state, credentials, or env.
3. Add a durable lifecycle intent file (healthy/crashed/intentional-shutdown/
   update-in-progress/restart-requested/maintenance) with atomic writes;
   supervisors and crash recovery honor it before resurrecting a service.
4. Route model calls through one provider router (primary, fallback,
   last-resort) with local 429/retry-after/circuit-breaker tracking; never
   fabricate quota numbers the provider did not expose.
5. Verify with the smallest runnable checks: compile, targeted tests for the
   new modules, diff-check on touched files. Leave trade strategy, stops,
   sizing, risk rules, and broker semantics untouched.

## Pitfalls

- Never call a lock-acquiring method from inside a held non-reentrant
  `threading.Lock` — the same thread blocks on itself and hangs instead of
  failing; hoist the lock-free read outside the `with` block or use `RLock`.
- Assert the real attribute path production code reads — a test guessing the
  shape passes on unrun shards and fails where it matters.
- On Windows when the Hindsight CLI installer targets the wrong platform, use
  HTTP `POST /v1/{env}/banks/{bank}/memories` with
  `{"items": [{"content": ..., "context": ...}], "async": true}`
  instead of retrying the CLI.
- When the memory tool is at budget, do not delete entries to make room —
  write session detail to files and record only the index pointers elsewhere.
