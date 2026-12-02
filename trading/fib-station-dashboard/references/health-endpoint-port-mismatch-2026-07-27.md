# CopilotKit Health Endpoint Port Mismatch (2026-07-27)

## Problem
The `/api/health` endpoint's `connections.copilotkit` block checked ports
**4201** (intelligence) and **4401** (realtime) — the old Docker CopilotKit
ports. But CopilotRuntime actually runs on **port 3001**. Result: the
dashboard's COPILOTKIT status chip showed red/error even though the service
was healthy.

## Root Cause
The health endpoint hardcoded the old Docker-era ports. When CopilotKit
migrated from Docker containers (4201/4401) to a native Node.js server
(port 3001), the health check was never updated.

## Fix
In `scripts/windows_fib_station_server.py`, update the copilotkit connection
block (~line 746):

```python
# BEFORE (broken — checks dead Docker ports):
"copilotkit": {
    "intelligence": "http://127.0.0.1:4201",
    "realtime": "ws://127.0.0.1:4401",
    "intelligence_open": _tcp_open("127.0.0.1", 4201),
    "realtime_open": _tcp_open("127.0.0.1", 4401),
},

# AFTER (correct — checks live CopilotRuntime):
"copilotkit": {
    "intelligence": "http://127.0.0.1:3001",
    "realtime": "ws://127.0.0.1:3001",
    "intelligence_open": _tcp_open("127.0.0.1", 3001),
    "realtime_open": _tcp_open("127.0.0.1", 3001),
},
```

## Verification
```bash
curl -s http://127.0.0.1:5000/api/health | python -c "
import json,sys; d=json.load(sys.stdin)
ck=d['connections']['copilotkit']
print(f'intelligence: {ck[\"intelligence\"]} open={ck[\"intelligence_open\"]}')
print(f'realtime: {ck[\"realtime\"]} open={ck[\"realtime_open\"]}')
"
# Should show: intelligence: http://127.0.0.1:3001 open=True
```

## Pitfall: __pycache__ Stale Bytecode
After editing `windows_fib_station_server.py`, the server may load cached
`.pyc` bytecode instead of the updated source. Symptom: the health endpoint
still returns old values even after restarting the server.

Fix:
1. Delete `scripts/__pycache__/` in the project directory
2. Start with `python -B` flag (skip bytecode caching)
3. Kill ALL existing server processes (check for duplicates with
   `wmic process where "commandline like '%windows_fib_station_server%'"`)
4. Wait 3s for TIME_WAIT ports to clear
5. Start fresh

The server's `_kill_duplicate_instances()` (now disabled) would sometimes
kill the WRONG process (bash shells with the script name in cmdline) while
leaving the actual stale server alive.
