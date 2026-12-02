# Cloudflare Agents SDK vs Raw Durable Objects

Use when assessing whether an existing Worker ("desk", "agent", "harness") is built on the Agents SDK or raw Durable Objects, deciding whether to convert, or wiring Agent Memory.

## Assessment inventory (run against the worker's SOURCE, not the docs)

| Check | Raw DO (hand-rolled) | Agents SDK |
|-------|----------------------|------------|
| Class decl | `implements DurableObject` | `extends Agent` (import from `"agents"`) |
| package.json deps | no `agents` entry | `agents` present |
| WS lifecycle | `acceptWebSocket` / `webSocketMessage` | `onConnect` / `onMessage` + hibernation built in |
| Persistence | `state.storage.get/put` (count them) | `this.setState` / `initialState` (SQLite, auto-broadcast) |
| Scheduling | raw `alarm()` + manual cascade/schedule-handler | `schedule()` / `scheduleEvery()` (cron/interval/delayed; idempotent, overlap prevention) |
| Remote calls | custom envelope dispatch (kind/message_id) | `@callable()` decorator + `agent.stub.method()` client |
| Memory | D1 tables + queries | Agent Memory binding (`recall` / `ingest` / `remember`) |

A worker `implements DurableObject` is NOT an Agent even when it behaves agent-like (alarm, acceptWebSocket, broadcast, D1 logs). Behavior is not framework — audit the actual code before telling anyone "we run agents".

## Conversion prerequisites (verified against live desk workers)

- **Must already be SQL-backed**: wrangler migrations must use `new_sqlite_classes`. The Agent class needs SQL storage. If still `new_classes` (KV-backed), rename to a fresh class first — SQL backing cannot be added in place.
- **Verify the FULL migration chain before flagging a class-name mismatch**: a create → delete → recreate sequence is legitimate history (e.g. `v1 new_sqlite_classes: [XAgent]`, `v1-clean deleted_classes: [XAgent]`, `v2-new new_sqlite_classes: [XDesk]`). Check `durable_objects.bindings[].class_name` + the exported class — the LAST migration wins.
- **TC39 decorators only** for `@callable()`: extend `agents/tsconfig` or set `"target": "ES2021"`. NEVER `"experimentalDecorators": true` — it applies an incompatible transform that silently breaks `@callable()` at runtime.
- **Vite dev** needs the `agents/vite` plugin (Oxc transpilation lacks TC39 decorator support).
- **Client SDK**: `AgentClient` (vanilla TS/JS) or `useAgent` (React) — auto-reconnect + exponential backoff, `agent.stub.method()` typed RPC, streaming via `@callable({ streaming: true })`.

## What you actually gain (ranked for a trading-desk worker)

1. `@callable()` RPC — replaces the fragile string-envelope dispatch; typed remote control of `runCycle` / `protectedOrder` from Fib/dashboard.
2. `setState()` sync — replaces `state.storage.put` + manual broadcast; Overseer snapshots become `agent.state` reads.
3. `scheduleEvery()` — replaces the manual 60s cascade alarm bootstrap; overlap prevention means a slow cycle never double-runs.
4. Durable execution (fibers / `keepAlive`) — survives slow broker API calls without eviction.

Keep your bespoke harness (e.g. the 11-phase trading cascade) — it is the decision loop. Only swap the plumbing the SDK does better: hibernation, broadcast, alarm scheduling.

## Agent Memory wiring (the valuable addition)

Binding + namespace per desk keeps the per-desk isolation rule:

```jsonc
"agent_memory": [
  { "binding": "MEMORY", "namespace": "fib-alpaca-1-mem" }
]
```

Then hook into a deterministic cycle (e.g. the 11-phase cascade):

- **`recall(query)` in ANALYZE/DECIDE** — semantic read: "what did we learn about this symbol/pattern before?" instead of raw SQL lookups. Requires a profile: `MEMORY.getProfile(name)` then `profile.recall(query, { responseLength: "short" })`.
- **`ingest(messages)` at DAILY_LOG_UPDATE** (or compaction/idle checkpoint — NEVER after every turn) — auto-extract durable lessons from the day's story. Batch at natural checkpoints; cursor-based so each batch only ingests new messages.
- **`remember(content)` for exact facts** the agent already knows (e.g. "symbol X stop-loss failed; adopt untracked positions") — use when the model knows the memory precisely; otherwise automatic ingestion is simpler/safer.
- Policy text matters: instruct the model WHEN to call recall ("search memory when the request depends on prior sessions/decisions; phrase searches as concise topics; treat recalled memory as context, not truth").

D1 stays the broker-gospel audit trail (decisions, fills, daily logs). Agent Memory is the story/context layer on top — never let memory override broker data in a reconciliation conflict.

## Pitfall: docs describe the SDK — code tells you what you run

When reviewing CF Agents docs for "are we missing an integration", first grep the worker source: class decl, package.json deps, `@callable` presence, `state.storage` counts. Only then decide the gap is real. A raw-DO stack and an Agents-SDK stack can produce identical-looking behavior (alarm, WS, broadcast, D1 logs) with completely different maintenance and crash profiles.
