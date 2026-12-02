# Dual-Profile Chat Routing Diagnosis (2026-08-11)

Context: user reported the Fib Station chat not connecting to both Hermes agent
profiles — the overseer card returned `Profile error: network error`. Question
asked: "should I add the alpaca MCP server to this profile?"

## Key conclusion: DO NOT add the Alpaca MCP server to the default/overseer profile

The overseer (`default`) is a **read-only surface by design**:

- `AgentTopologyRegistry.get("default")` → `role="overseer"`, `can_execute=False`,
  `execution_broker=None`, `mcp_servers=("ruflo",)`.
- It does NOT call Alpaca MCP for broker answers. The server injects a
  read-only broker snapshot at request time via
  `_read_only_broker_context(bridge, profile_id)` (collects `alpaca.account`,
  `positions`, `orders` from the bridge, no mutation).
- Verified live: the overseer answered an equity question (`$7,092.98`) WITHOUT
  the Alpaca MCP server enabled.
- Adding the Alpaca MCP server to `default` would grant execution tooling to an
  agent explicitly defined as execution-incapable — a capability/security
  mismatch, not a fix.

So a future session should never "fix" a broken overseer chat by adding broker
MCP servers to the default profile's config. The fix is elsewhere (see below).

## Valid profile IDs and aliases

From `hermes_profile_runtime.py`:

- Valid profile ids (from `AgentTopologyRegistry.all()`): `default`,
  `hermes-trading`, `moomoo`, `hermes-trading-2`.
- `'overseer'` alone is NOT a profile id — `normalize_profile_id('overseer')`
  raises `ProfileRuntimeError: Unknown Hermes profile`. Use `'default'`, or the
  alias `'hermes-overseer'` / `'hermes overseer'` → `default`.
- The frontend overseer card uses `mkSkeleton('default', 'Hermes-Overseer', ...)`
  so its `agentId` is already `default` — correct, no change needed.

## Cold-start race (the real culprit)

When Fib Station first boots, the FIRST `/api/agent/chat` or `/api/ag-ui` call
to a profile can return:

```
{"error": "Hermes profile default failed: unknown error", "status": "profile_error"}
```

or, in the browser footer, `Profile error: network error`. This is the cold
start of the `hermes -z` subprocess spin-up, NOT a routing bug and NOT a missing
MCP server. A retry resolves it. Do not chase MCP config or routing on the first
failure — re-run the same call once (or twice) and it returns `status: completed`.

### Reproduce / confirm cold-start vs real break

```bash
# Standalone — works fine from root hermes home:
cd /c/Users/germi/AppData/Local/hermes && timeout 60 hermes -z "hi" -t skills

# With HERMES_HOME pointed at a profile, the key must reach the subprocess:
# (without OPENROUTER_API_KEY in the child env you get "No inference provider
# configured" — that's an env leak, not an MCP problem)
```

## Definitive verification (both profiles, end-to-end)

Use the AG-UI SSE route (what the dashboard footer/cards actually call), and
confirm the stream COMPLETES — not just that it starts:

```bash
# Run each profile; expect RUN_STARTED → ... → RUN_FINISHED (no RUN_ERROR)
timeout 90 curl -s -N -X POST http://127.0.0.1:5000/api/ag-ui \
  -H 'Content-Type: application/json' \
  -d '{"agentId":"default","threadId":"v2:overseer:check",
       "agentName":"Hermes-Overseer",
       "message":"reply with exactly the single word OK"}' \
  | grep -oE '"type":"[A-Z_]+"' | sort | uniq -c
# expect: RUN_STARTED, STATE_SNAPSHOT, ACTIVITY_SNAPSHOT,
#         TEXT_MESSAGE_START/END, STATE_DELTA, RUN_FINISHED  (each ×1)

# Repeat for hermes-trading.
```

You can also confirm via the synchronous `/api/agent/chat` route — both should
return `{"status":"completed","runtimeProfileId":"<profile>"}`.

## Reason about it before editing config

Order of checks when a profile chat errors:
1. **Is Fib Station up?** `curl http://127.0.0.1:5000/api/status` returns a JSON
   not-found (not connection refused) when up.
2. **Transient cold-start?** Retry `/api/agent/chat` once or twice.
3. **Env leak?** Run `hermes -z` from the profile home — if "No inference
   provider configured", the child env lost `OPENROUTER_API_KEY` (check
   `child_environment()` merge, not MCP config).
4. Only if genuinely broken: check routing (profile id vs alias) and the
   `_read_only_broker_context` injection — NOT the overseer's MCP list.
