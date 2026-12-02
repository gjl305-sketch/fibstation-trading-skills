# Real Captured Process Trees (2026-07-21 audit)

These are the actual `Get-CimInstance` snapshots from the 2026-07-21 audit
that motivated this skill. Reference them when a future session sees similar
state and wonders if it's "broken".

## The "healthy" chain (the one prior sessions misdiagnosed as duplicates)

```
Name            : hermes.exe
ProcessId       : 7436
ParentProcessId : 9472
WorkingSetSize  : 3,883,008   (~3.7MB)
CommandLine     : "C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe"
Role            : Electron desktop pool manager (NOT the gateway)

Name            : python.exe
ProcessId       : 3592
ParentProcessId : 7436   (child of hermes.exe)
WorkingSetSize  : 3,887,104   (~3.7MB)
CommandLine     : "C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe"
                  "C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe"
Role            : Venv wrapper — the desktop app spawned this python with the
                  hermes.exe script as the program. Has no children, holds
                  no ports. Looks like a duplicate but is the layer 2 wrapper.

Name            : python.exe
ProcessId       : 4332
ParentProcessId : 3592   (child of PID 3592)
WorkingSetSize  : 175,243,264   (~167MB, working set)
CommandLine     : "C:\Users\germi\AppData\Roaming\uv\python\cpython-3.11-windows-x86_64-none\python.exe"
                  "C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe"
Role            : **THE LIVE GATEWAY.** This is the deepest python, the one
                  re-exec'd through the uv base Python, the one that holds
                  the Telegram long-poll, the one that owns all cron jobs.
                  **DO NOT KILL.**
```

The key tell: **the deepest python is in `%APPDATA%\Roaming\uv\python\...`**
and the intermediate wrapper is in `venv\Scripts\`. They are different
interpreters, and the chain is how a uv-managed venv re-executes the
gateway script.

## The session sandbox (this is the agent's own process, not a "duplicate")

```
Name            : python.exe
ProcessId       : 9192
ParentProcessId : 4332   (child of the live gateway)
WorkingSetSize  : 4,108,288   (~3.9MB)
CommandLine     : C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe
                  C:\Users\germi\AppData\Local\Temp\hermes_sandbox_xxxxxx\script.py
Role            : Sandbox wrapper for THIS agent session

Name            : python.exe
ProcessId       : 1480
ParentProcessId : 9192   (child of PID 9192)
WorkingSetSize  : 12,738,560   (~12.1MB)
CommandLine     : "C:\Users\germi\AppData\Roaming\uv\python\cpython-3.11-windows-x86_64-none\python.exe"
                  C:\Users\germi\AppData\Local\Temp\hermes_sandbox_xxxxxx\script.py
Role            : **Sandbox executor** — the agent's tool calls run here
```

This is normal. The sandbox pattern spawns a fresh python under the
gateway's supervision, runs the agent's tools in it, and tears it down when
the turn ends. **Do not treat this as a duplicate process** — it is the
agent's execution context.

## Listening ports vs PIDs (the user-facing port map)

A healthy Hermes system has these ports bound, mapped to PIDs:

| Port | Expected PID type | Source |
|------|-------------------|--------|
| 5000 | windows_fib_station_server.py (native) | Fib Station |
| 11111 | Moomoo OpenD (proprietary C++ daemon) | moomoo OpenD |
| 8000 | germi-api-1 Docker container | Honcho API |
| 20128 | omniroute Docker container | OmniRoute |
| 7687 | Docker daemon (if Docker Desktop is installed) | Docker Desktop |
| 5432 | germi-database-1 Docker container (internal only) | pgvector |
| 6379 | germi-redis-1 Docker container (internal only) | redis |
| 9222 | Chrome with --remote-debugging-port=9222 | Chrome DevTools |

**The live gateway (PID 4332 in our example) does NOT hold any of these
ports.** It holds the Telegram long-poll to api.telegram.org (a remote
connection, not a local listening port).

If a user-facing port is down, the gateway is innocent. The fix is to
restart the specific service that owns that port, not the gateway.

## What an unhealthy state looks like

Bad pattern 1 — gateway missing entirely:
```
hermes.exe  (Electron, alive)
  └─ venv\Scripts\python.exe  (no children)
```
Fix: launch a new gateway. `pythonw.exe -m hermes_cli.main gateway run` from
the venv, or run `Hermes_Gateway.cmd` (which handles the cleanup + dedup).

Bad pattern 2 — multiple gateways fighting:
```
hermes.exe  (alive)
  └─ venv\Scripts\python.exe  (one wrapper)
       └─ uv python  (gateway A)

... and ALSO ...

pythonw.exe  (PID 9999, separate launch, not under hermes.exe)
  └─ uv python  (gateway B, also a hermes_cli gateway run)
```
Fix: this is a real duplicate. Both gateways will fight for the Telegram
long-poll. Kill the one that is NOT under hermes.exe (the orphan) and let
the desktop-managed one keep running.

Bad pattern 3 — gateway alive but ports are all closed:
```
hermes.exe  (alive)
  └─ venv\Scripts\python.exe  (alive)
       └─ uv python  (gateway PID 4332, alive, ~178MB)
```
And `netstat -ano` shows 0 listening ports other than the gateway's
Telegram long-poll. The gateway is healthy, but the **services it
orchestrates** (Fib Station, Moomoo OpenD, Honcho) are not running.

Fix: restart the missing services one at a time, not the gateway.

## What to capture in YOUR diagnostic

If you find yourself in a confusing state, save a `Get-CimInstance` snapshot
to a file in `logs/diag-snapshots/YYYY-MM-DD-HHMM.md` so future sessions
have ground truth. Include:
- Process tree with parent PIDs
- Netstat listening ports
- Last 50 lines of `gateway.log`
- Last 20 lines of each Docker container's logs

This is the kind of artifact that, if the user asks "what was the system
state when you said X", lets you give a factual answer instead of guessing.
