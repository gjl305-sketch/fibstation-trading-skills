# Honcho Stale Context Injection — Diagnosis & Workaround

Captured 2026-08-16. When Honcho auto-injects `memory-context` into the system
prompt, that context can be **stale relative to the current session** — it
reflects what Honcho last knew, not what is actually true right now.

## Symptom

You check `honcho_context` and it reports state from a **prior session** (e.g.
"Gateway PID 14864, Fib Station PID 12836 running on port 5000") while the
**actual current state** differs (e.g. "Gateway PID 10332 on port 8644, Fib
Station DOWN, Moomoo OpenD DOWN"). The injected context contradicts reality.

## Root Cause

Honcho's auto-injection (`hybrid` / `context` recall modes) assembles the base
context block from:
1. Session summary (auto-generated)
2. User representation (accumulated model)
3. AI peer card (identity)

The **session summary** and **representation** are only refreshed when Honcho
makes a context API call (governed by `contextCadence`, default 1 = every turn).
But the representation can lag if:
- The last Honcho session wrote observations that haven't been reconciled by
  the deriver yet
- The deriver container is running but processing a backlog
- The user's actual state changed between sessions (new PIDs, services
  started/stopped, config edits) but Honcho hasn't observed the new state

The injected `memory-context` block in the system prompt is a **snapshot**, not
a live query. It shows you what Honcho thought was true at injection time.

## Diagnostic Sequence

1. **Spot the contradiction.** The injected context says X, but
   `netstat -ano` or `hermes gateway status` says Y.

2. **Check the source timestamp.** The memory-context block includes session
   IDs and dates. If they're from a prior session (e.g. 2026-08-11), the context
   is stale.

3. **Verify actual state directly.** Do NOT trust the injected context for
   operational decisions (PIDs, ports, service health):
   ```bash
   netstat -ano | grep LISTEN          # actual listening ports
   hermes gateway status               # actual gateway PID
   curl http://127.0.0.1:8000/health   # actual Honcho API health
   docker ps -a --format '{{.Names}}|{{.Status}}' | grep germi
   ```

4. **Refresh Honcho's view.** If you need Honcho to know the current state,
   write a honcho_conclude with a timestamped correction.

## Rule

**honcho_context and the auto-injected memory-context block are authoritative
for user identity, preferences, and communication style — but NOT for runtime
state (PIDs, ports, service health, gateway status).** Always verify runtime
state directly via netstat, hermes gateway status, and curl before acting
on it. When the two disagree, the actual state wins — not the injected
context.

This is especially dangerous for process management: if Honcho says "gateway
PID 14864 is running" but the actual PID is 10332, killing 14864 would do
nothing (or kill a stale process), while the real gateway on 10332 would be
left alone. See hermes-process-diagnostics for the full PID-to-port-to-log
mapping sequence.

## Related

- references/working-bots.md — stale bot token inventory (tokens expire,
  verify with getMe before use)
- references/honcho-v3-conclusions-bug.md — write-path bugs that prevent
  corrections from persisting
