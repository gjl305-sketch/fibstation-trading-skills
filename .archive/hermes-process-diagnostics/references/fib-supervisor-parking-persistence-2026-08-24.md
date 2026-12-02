# Fib Supervisor Parking & Persistence — 2026-08-24

## The Problem
`scripts/fib-supervisor.ps1` has a safety net: after `MAX_RESTARTS=2` consecutive restarts of fib-station, it sets `parked: true` and stops auto-relaunching. **This safety net was silently defeated** because:
- `$restarts`/`$parked` were in-memory only
- Windows Task Scheduler (`RestartCount=3`/`RestartInterval=5min`) independently relaunches the **supervisor SCRIPT itself** on unlogged exception
- Each Task Scheduler relaunch wipes the in-memory counter → crash-loop for hours instead of parking

## Fix Applied (Commit 61470c1)
Added `Save-SupervisorState` / `Load-SupervisorState` functions that persist to `logs/fib-supervisor.state.json` (atomic write, already `.gitignore`d via `*.state.json` rule).

**Four mutation points now persist:**
1. `MAX_RESTARTS` reached → `parked = $true; restarts = 2`
2. Successful health check → `parked = $false; restarts = 0`
3. Manual restart accepted → state loaded from disk, counter incremented
4. Supervisor script exits (any terminating exception) → state saved before death

## State File Schema
```json
{
  "fib-station":  { "parked": true,  "restarts": 2 },
  "desk-agent-alpaca-1":  { "parked": false, "restarts": 0 },
  "desk-agent-alpaca-2":  { "parked": false, "restarts": 0 }
}
```

## Manual Clear Procedure (When Parked)
```bash
python3 -c "
import json
with open('logs/fib-supervisor.state.json') as f:
    s = json.load(f)
s['fib-station']['parked'] = False
s['fib-station']['restarts'] = 0
with open('logs/fib-supervisor.state.json', 'w') as f:
    json.dump(s, f, indent=4)
"
# Then restart the server
```

## Verification
- Confirmed working live: a supervisor bounce at 23:36:42 successfully logged `[state] loaded from disk`
- After this fix, the 01:54 parking was the first time the circuit breaker actually caught the loop

## Key Takeaway for Diagnostics
When a Windows service appears to "crash loop forever without parking":
1. Check if the **supervisor itself** is being relaunched by Task Scheduler
2. Look for in-memory counters that don't survive process boundaries
3. Persist counters to disk at ALL mutation points, not just the "happy path"