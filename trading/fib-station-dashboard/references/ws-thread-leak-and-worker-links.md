# Fib Station WS thread-leak crash + worker-link model + cron ownership

## Connection model (authoritative)

Fib Station ingests exactly ONE WebSocket per CF desk Worker (outbound `:443` to
Cloudflare, `scripts/bridge/advisory/agent_link.py` → `WorkerIngress`). Local
`:5001` (account_ws) is the fan-out *consumer* hub — browser tab + bridge owner,
NOT ingestion. `:5000` = HTTP polls. There is no other ingestion; yfinance if
used is a data fetch, not a WS fan-in.

Inventory (Windows):
```bash
netstat -ano | grep -E ':5001|:5002' | grep ESTABLISHED
# owner PIDs: PowerShell Get-CimInstance Win32_Process for each remote PID
netstat -ano | grep ' <fib_pid>' | grep ESTABLISHED   # :443 outbound = Worker links
powershell -NoProfile -Command "(Get-Process -Id <fib_pid>).Threads.Count"
```

## Crash mechanism (the park loop)

`websockets.sync` spawns 3-5 library threads per connection (`keepalive`,
`recv_events`, `get_next_frame`). A CF Worker that dies/hibernates without a
close frame leaves those threads parked in `join()`/`_wait_for_tstate_lock`;
every reconnect adds more. When the pile reaches hundreds (observed 197 → 1,579
in threaddumps), `ThreadingHTTPServer` cannot spawn a thread for `/api/health`,
the supervisor logs `[grace] unhealthy, process alive` → `[wedged]` → force-kills
BOTH PIDs → relaunch → the pattern repeats (park after MAX_RESTARTS). Server logs
show no traceback — just `ConnectionClosedError: sent 1011 (internal error)
keepalive ping timeout; no close frame received` on `worker_ingress[...]`.

Hibernation is CLOUDFLARE-side (DO WebSocket Hibernation API), not a Fib param:
websockets 15's sync `serve()`/`connect()` expose no `max_keepalive_timeout`.
Fib's job is to bound/reap its own WS threads; the Worker owns hibernation.

## Fix (idle reapers, both sides)

1. **Server→Worker `WorkerIngress._receive_loop`** (`agent_link.py`): drop a
   socket that receives nothing for a stall timeout (30s) by raising
   `AgentLinkError("worker bridge stalled (idle timeout)")` — `_run()`'s exception
   path then falls back to the bounded HTTP snapshot poll (`/internal/snapshot`)
   which is the DESIGNED fallback, so no data gap. This kills the parked
   keepalive threads instead of letting them accumulate.
2. **Local consumer hub `AccountWebSocketServer`** (`account_ws.py`): idle
   clients (tab/poller that stops sending) timeout via
   `FIB_ACCOUNT_WS_IDLE_TIMEOUT` (default 600s) and are torn down — a legitimate
   subscriber is kept alive because `hub.publish()` calls `send()` per event.
3. HTTP already bounded: `MAX_CONCURRENT_REQUESTS = 96` on the
   `ThreadingHTTPServer` subclass + `daemon_threads = True` — keep, it is the
   backstop that stops the wedge even if the WS leak returns.

Verify after restart: `Threads.Count` stays bounded (~27-40, NOT climbing toward
90+, and no sudden 100+ when a Worker link drops).

## Diagnosis recipe

1. `logs/fib-supervisor.log` — timeline: `[dead]` / `[grace]` x3 → `[wedged]` →
   `[stop] killing PID x` → `[start]`. Rapid-fire `[dead]` relaunches with no
   traceback = cap exhaustion, not a Python fault.
2. `logs/fib-station-threaddump-<pid>-*.log` — classify thread stacks into
   buckets (HTTP `handle_one_request`/`socket.readinto`, WS `recv_events`/
   `get_next_frame`/`keepalive`, `join`). Hundreds in WS = the leak.
3. `.err.log` — count `keepalive ping timeout` / `opening handshake failed`;
   both are consequences, not causes.
4. Sample `Threads.Count` 3x over ~15s: stable = not actively refilling.

## Restart path (never start-fib-station.ps1 when up)

The launcher no-ops if port 5000 is already listening. To reload code: stop the
two `pythonw ... windows_fib_station_server.py` PIDs (parent+child chain) via
`Stop-Process -Force`, confirm port free, then `FibSupervisor` relaunches on its
~60s watchdog cycle (state file shows `restarts`/`parked` — do not edit it to
force anything; supervisor re-reads state only at ITS start). Verify HTTP 200 +
re-sample thread count. `start-fib-station.ps1` IS the supervisor's relaunch
path — a manual run while up just prints "already running".

## Cron ownership migration (local exec → CF Workers, 2026-09-06)

User mandate: NO local execution layer. Each desk Worker owns its crons via
`wrangler.jsonc` triggers → `scheduled()` → `desk.internal/internal/cycle` →
`runCycle()` → `protected_order.ts` places broker-side brackets with trailing
stops (equity `order_class=bracket`; crypto separate stop+target after fill).

The local `fib_cron` scheduler (`scripts/cron/fib_cron.py`, Task Scheduler
`FibStationCron-alpaca-<n>`, jobs in `scripts/cron/jobs.json` + per-desk
`scheduler/jobs.json`) ran stop-loss guardians, EOD flattens, premarket scans,
position alert cycles, crypto scalpers — all now DISABLED (backed up `.bak-*`),
kept for rollback only.

Safe removal procedure (never nuke blindly):
1. VERIFY the CF Worker owns the job before disabling local — check
   `protected_order.ts` places the protective order and `wrangler.jsonc` has
   a trigger that drives `runCycle()`.
2. Disable Scheduled Tasks: `Stop-ScheduledTask` + `Disable-ScheduledTask` for
   `FibStationCron-alpaca-<n>`.
3. In each jobs.json: set `enabled:false` (keep definitions) + copy `.bak-<ts>-*`.
4. Kill orphaned `fib_cron.py poll` daemons (parent+child chains, one per desk).
5. KEEP (not execution): `telegram-command-handler` (comms relay),
   `FibOverseerBridgeOwner` (`bridge/adapters/hermes/ws_agent.py --owner
   hermes.overseer` — the hermes-agent↔Fib bridge), `FibSupervisor` (watchdog).
6. Never re-enable a local execution job on a whim — the Worker's cron owns it.

## x-dc inline-script syntax check pitfall

The dashboard app (`index.html`) is a DC template; the real JS lives in a
`<script type="text/x-dc" data-dc-script ...>[\s\S]*?</script>` block. Editing
index.html and iterating in the browser without a REAL parse of that block is
how a wedge creeps in:
- A naive `<script[^>]*>([\s\S]*?)</script>` match grabs the WRONG block (the
  first `<script>` is inside an HTML comment) — `node --check` then reports a
  false syntax error or writes 0 bytes.
- `new Function(block)` fails on statement-level code (it wraps in a function
  body); `vm.Script` passes even when the browser rejects the text (**not a real
  parser for this check**).

Correct extraction + check:
```bash
python -c "import re; h=open(r'index.html',encoding='utf-8').read(); m=re.search(r'<script type=\"text/x-dc\"[^>]*>([\\s\\S]*?)</script>', h); open(r'$LOCALAPPDATA/Temp/dc-check.js','w',encoding='utf-8').write(m.group(1))"
node --check "$LOCALAPPDATA/Temp/dc-check.js"
```
`node --check` returning OK is the only green light before reloading the tab.
Symptom of a bad block: page renders ~1,000 chars (header only) with zero
console errors because the template runtime swallows the parse failure.
