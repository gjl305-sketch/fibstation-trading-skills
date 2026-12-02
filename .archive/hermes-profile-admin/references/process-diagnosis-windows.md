# Windows Hermes Process Diagnosis — Read Before Killing Anything

**Reference doc compiled 2026-07-21 after a near-miss incident where a previous session tried to kill the live gateway based on a misdiagnosis of "duplicate python processes."**

## TL;DR

On a healthy Hermes-on-Windows install, Task Manager will show **TWO python.exe rows per gateway**. They are NOT duplicates — they are a parent→child chain that the uv-venv contract requires. **Killing the larger one kills the live gateway and your own agent session.**

If you are tempted to "clean up the duplicates" — **stop and read the diagnosis sequence below.** The fix is almost always to update memory, not to kill processes.

## The parent→child chain (verified)

```
hermes.exe (Electron, ~4MB)              ← PID A
  └─ venv\Scripts\python.exe (~4MB)       ← PID B (wrapper)
       └─ Roaming\uv\python\cpython-3.11...python.exe (~178MB)  ← PID C (live gateway)
```

| PID | Image | RAM | Role |
|-----|-------|-----|------|
| A | hermes.exe | ~4MB | Desktop pool manager (Electron shell) |
| B | venv\Scripts\python.exe | ~4MB | Spawns the gateway child; loses the port race to C |
| C | Roaming\uv\python\cpython-3.11...python.exe | ~178MB | The live Hermes gateway |

All three are the same logical gateway. The re-exec through uv's base interpreter is the venv's contract. Suppressing it breaks the venv.

## The correct diagnosis sequence

```powershell
# 1. Parent chain — confirms parent/child relationship
Get-CimInstance Win32_Process |
    Where-Object { $_.CommandLine -match 'hermes|python' } |
    Select-Object Name,ProcessId,ParentProcessId,WorkingSetSize,CommandLine |
    Format-List

# 2. Port binding — only the actual gateway owns the port
netstat -ano -p TCP | findstr LISTENING

# 3. Log tail — last 30 lines
Get-Content "$env:LOCALAPPDATA\hermes\logs\gateway.log" -Tail 30
```

## Decision matrix

| Symptom in Task Manager | Real cause | Action |
|------------------------|-----------|--------|
| Two python rows: 4MB + 178MB | Normal parent→child | **DO NOTHING** |
| `pythonw.exe` (no console) | The hidden gateway process | Verify with `tasklist /FI "IMAGENAME eq pythonw.exe"` |
| Port 5000/11111/8767 not listening | Separate service (Fib Station / Moomoo OpenD / Dashboard v3) needs manual launch | Start the service, not kill the gateway |
| `docker ps` empty | Docker Desktop not installed/running, OR no containers defined | Start Docker Desktop, then `docker ps -a` to see if containers exist |
| Docker containers all `Exited (255)` | Containers crashed during startup (port race, missing env) | Restart in dependency order: redis → database → deriver → api |
| `hermes.exe` not running | Desktop app not running; gateway should still be in Task Scheduler | Check `Hermes_Gateway` task state — is it disabled? |

## The "two python rows" anti-pattern in prior memory

The previous entry in `hermes-profile-admin` SKILL.md claimed:

> "To keep only venv-Python instances, configure the desktop app's `ensureRuntime()` to prefer `venvPython` exclusively — otherwise the uv duplicates re-spawn on every pool restart."

**This is wrong.** The chain is intentional. Don't try to "fix" it. The dedup guards exist at:
- `Hermes_Gateway.cmd` — Hermes.exe existence check (skips second launch)
- `mcp_tool.py` — cross-process MCP server kill by name (handled by `mcp-proliferation-fix` skill)

## When a kill IS warranted

Only kill a PID if ALL three are true:
1. PID is the root of the chain (not a child wrapper) — verify via ParentProcessId
2. Port binding shows the PID actually owns the service port — verify via `netstat -ano`
3. Log tail shows the process is actually broken (not just idle or a wrapper) — verify via log

If any one is false, you are about to kill the wrong process. Re-diagnose.

## Docker-specific recovery

When `docker ps -a` shows containers in `Exited (255)`:

```powershell
# Restart in dependency order, with proper cool-down
docker start germi-redis-1
Start-Sleep 2
docker start germi-database-1
Start-Sleep 3
docker start germi-deriver-1
Start-Sleep 3
docker start germi-api-1
Start-Sleep 4
docker ps --format "{{.Names}}|{{.Status}}"
```

If `docker ps` itself errors with `npipe://./pipe/dockerDesktopLinuxEngine` — **Docker Desktop is not running or not installed**. Don't loop on `docker start` — start Docker Desktop first, then re-run. Check for `~\AppData\Local\Programs\Docker\Docker\Docker Desktop.exe` to confirm install state.

## Stale memory warning

The MEMORY.md and USER.md entries about "Docker: 16+ containers running" or "5 profiles each with their own gateway" can rot fast. Treat them as **hypotheses to verify, not facts**. Always cross-check with `docker ps` and `netstat` at session start. The verified state as of 2026-07-21:

- 5 active Docker containers (omniroute + 4-stack Honcho: api, deriver, redis, database) — single profile
- 1 gateway process (default profile), PID 4332, 178MB
- Hermes_Gateway scheduled task DISABLED by design (cmd script handles dedup)
