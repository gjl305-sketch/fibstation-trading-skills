---
name: hermes-process-diagnostics
description: >-
  Diagnose Hermes process and service state on Windows BEFORE taking any kill,
  restart, or repair action. Covers the parent→child Python chain (hermes.exe
  → venv python → uv python) that is BY DESIGN and looks like duplicates,
  the mandatory PID→port→log mapping sequence, narrow-scope kill patterns, and
  the diagnostic sequence for Honcho Docker-stack health (api/deriver/redis/db).
  Use when something "looks like a duplicate", when prior sessions killed
  the wrong process, when a user-facing port is down, when the gateway is
  unresponsive, or any time a "kill it and restart" instinct kicks in.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [diagnostics, process-management, windows, kill-safety, hermes, honcho]
    category: devops
when_to_use:
  - Task Manager shows multiple python processes and you don't know which is the gateway
  - A user-facing port is down (5000, 11111, 8767, 8000, 20128, 4201, 4401, 9222)
  - The user said "you keep killing your own process" or "fix root cause before shutting down"
  - You are tempted to "kill the duplicate" or do a blanket `taskkill /IM pythonw.exe`
  - The Honcho Docker stack has crashed containers
  - Anything labelled "zombie", "duplicate", or "stale" in a Hermes process
when_not_to_use:
  - Single profile, no MCP, you actually have evidence the gateway is dead
  - Linux/macOS (Windows-specific commands in this skill)
  - Non-Hermes process management
---

# Hermes Process Diagnostics (Windows)

**The single rule this skill exists to enforce:** *Before killing ANY Hermes/python PIDs, run netstat + Get-CimInstance to map PID→port→log file. If the PID is the live gateway (~178MB uv python, active CPU), do not kill it.*

This skill was created in direct response to a recurring failure pattern: a prior session saw multiple python rows in Task Manager, assumed they were duplicates, and "cleaned up" by killing the larger one — which was the only working gateway. The user explicitly called this out:
> *"next time fix root cause before accidently shutting yourself down"*
> *"you keep killing your own process"*

The pattern was: assumed duplicates → blanket taskkill → gateway down → confused "why are no ports listening" diagnosis → tried to restart and got nothing.

## When to Load This Skill

Load this skill **proactively** whenever you encounter:
- Any "zombie", "duplicate", or "stale" label on a Hermes/python process
- More than one python.exe in Task Manager
- A user-facing port that should be listening but isn't
- A previous session that reported "no ports listening" after killing PIDs
- A Docker container exit-255 / crash loop
- A `honcho_conclude` write that returns "Failed to save conclusion" (likely the v3 server-side bug, not your schema)
- User says "X doesn't exist anymore" or "those containers don't exist" — see **Interpretation pitfall** below

## The 5-step Diagnostic Sequence

Always run these in order. Do NOT skip to step 4 without completing 1-3.

### Step 1: Process tree snapshot
```powershell
Get-CimInstance Win32_Process |
  Where-Object { $_.CommandLine -match 'hermes|pythonw|python.*hermes' } |
  Select-Object Name, ProcessId, ParentProcessId, @{N='WS_MB';E={[math]::Round($_.WorkingSet64/1MB,1)}}, CommandLine |
  Format-Table -AutoSize
```
Look for:
- The 3-level chain: `hermes.exe` → `venv\Scripts\python.exe` → `Roaming\uv\python\cpython-3.11-...python.exe`
- The deepest python is **~178MB** and has active CPU — that is the live gateway
- Working set >100MB + recent log activity = gateway, do not kill

### Step 2: PID→port map
```bash
netstat -ano -p TCP | findstr LISTENING
```
Then match each listening port to its PID via `Get-CimInstance Win32_Process -Filter "ProcessId=N"`. The healthy gateway holds the Telegram long-poll but **does not hold** the user-facing service ports (5000, 11111, 8767, 4201, 4401, 20128, 8000). Those are bound by separate services that have their own launch scripts.

### Step 3: Log tail
```bash
tail -50 C:\\Users\\germi\\AppData\\Local\\hermes\\logs\\gateway.log
```
A healthy gateway has:
- A recent `Gateway running` line (within last hour)
- A clean `Telegram connected (polling mode)` line
- No `atexit.hook` / `gateway.exit_clean` after the last start (those mean it died)

### Step 3b: Honcho API health (WSL or Docker)
If Honcho tools fail with "session could not be initialized", check the API endpoint directly:

```bash
# Docker path (if Honcho still on Docker):
curl -s http://127.0.0.1:8000/health
# WSL path (if Honcho migrated to WSL):
wsl -d Ubuntu -e bash -c "curl -s http://127.0.0.1:8000/health"
# Both should return {"status":"ok"}
```

**Three distinct failure modes** that all produce "session could not be initialized" from Honcho tools:

| API `/health` result | Root cause | Fix |
|---|---|---|
| Connection refused / empty | API container/process is down | `docker start germi-api-1` (or start WSL process) |
| `{"status":"ok"}` but tools fail | **Database or Redis container is Exited** — the API health endpoint only checks the FastAPI process, NOT its DB/Redis dependencies. Session initialization fails when the API tries to reach PostgreSQL/Redis. | `docker ps -a --format "{{.Names}}|{{.Status}}" \| grep -E "database\|redis"` → `docker start germi-redis-1 germi-database-1` → wait 5s → retry Honcho tool |
| `{"status":"ok"}` and tools return empty (not error) | Configuration issue (observation mode, memory limits, dream cycle) | See `honcho` skill → Cross-Profile Diagnostics, Steps 1-6 |

**Critical distinction:** `{"status":"ok"}` from `/health` does NOT mean the full Honcho stack is healthy. The API process starts and serves the health endpoint even when PostgreSQL and Redis are down — it only fails when a tool call triggers an actual database query. Always verify all 4 containers with `docker ps -a` when Honcho tools return hard errors, regardless of what `/health` says.

**Common cause of database/redis exiting (255):** Unclean host shutdown (reboot, Docker Desktop crash). The API container restarts via `--restart unless-stopped` and appears healthy, while database/redis stay Exited because they crashed during the unclean shutdown and weren't set to auto-restart, or their restart policy didn't trigger.

### Step 4: Decision tree
| Symptom | Action |
|---|---|
| Gateway PID has 178MB+ and recent log activity | **DO NOT KILL.** The chain is normal. |
| Gateway PID missing entirely | Check `Hermes_Gateway.cmd` exit. Re-launch with `pythonw.exe -m hermes_cli.main gateway run`. |
| A python process is 3-5MB and has no children | Likely a sandbox wrapper. Safe to leave or clean. |
| A python process has port 11111 bound (Moomoo OpenD) | That's a SEPARATE service. Kill with `--port 11111`, not blanket taskkill. |
| A python process has port 5000 bound (Fib Station) | That's a SEPARATE service. Don't kill — restart it via `windows_fib_station_server.py`. |
| Port 8767 (Dashboard v3) is down | **DO NOT bring it up.** It's stale. See `references/dashboard-v3-deprecated.md`. |
| Honcho container exited with code 255 | Restart it: `docker start germi-api-1` (and deriver, redis, database). |
| Honcho API `/health` returns OK but tools return "session could not be initialized" | Database and/or Redis container is Exited. The API health endpoint does not check DB/Redis connectivity. Run `docker ps -a --format "{{.Names}}\t{{.Status}}" \| grep -E "database\|redis"` and `docker start` any exited containers. Wait 5s, retry the Honcho tool call. |

### Step 5: Narrow-scope kill
If you must kill something, prefer the narrowest possible scope:
```bash
# Kill a hung Moomoo OpenD by port
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --port 11111

# Kill a specific MCP
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --name mcp-tradier

# Dry-run first to see what would die
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --dry-run
```

**NEVER** do this:
```bash
taskkill /IM pythonw.exe /F    # kills the gateway
taskkill /IM python.exe /F     # might kill the gateway
```

## CommandLine pattern queries self-match — phantom process pitfall

When you filter for a service with `Get-CimInstance Win32_Process -Filter
"CommandLine like '%token%'"` from a terminal tool, **your own query's wrapper
chain carries the literal token** (bash → python → powershell command lines all
contain the grep pattern) and matches itself. This once produced four phantom
"fib_cron processes" that were just the tool's own invocation layers — the
service was in fact not running at all.

**Rule:** before concluding a process exists, (a) resample 2–3 times a few
seconds apart — real short-lived spawns recur, query artifacts vanish with the
query, (b) exclude PIDs whose command line is your own query/interpreter chain,
or (c) run the probe from a `.ps1` **file whose path lacks the search token**
(file *content* is not in CommandLine, only the path is). A service the query
finds once but never again on resample is an artifact, not a runner.

Corollary: a scheduled task showing `Running` or a cron job table showing
`state: scheduled` is not proof anything executes — sample for the actual
process before classifying a component as live.

## Interpretation Pitfall: "X doesn't exist anymore" (captured 2026-07-21 19:35 CT)

When the user says something like "those containers don't exist anymore" or
"`user`/`ai` don't exist anymore", do NOT immediately translate that into a
destructive action. The phrase has at least four plausible scopes, and each
requires a different response:

| User said it about... | The fix is... |
|---|---|
| **Data structure** (Honcho peer alias, a config field) | Update the data structure. Don't touch the runtime service. |
| **Runtime service** (gateway, OpenD, dashboard) | The service is what doesn't exist — confirm before bringing it up, do not tear it down. |
| **Config entry** (a hostname, a peer name, a path) | Update the config. The underlying service is fine. |
| **Whole stack** (a Docker Compose set, a profile) | Confirm explicitly with the user before `docker stop` / `docker rm` / `taskkill`. |

**Real failure mode from this session (2026-07-21 19:35 CT):**
User said "those container dont exist anymore" in a follow-up to a Honcho peer
cleanup. I read it as "directive to remove the 4 Honcho Docker containers",
started `docker stop`/`docker rm` on `germi-api-1` and `germi-deriver-1`. The
user immediately said "no" — but the api container was already hard-removed
and had to be recreated from the `honcho-api:latest` image (which was still
in Docker cache). **What the user actually meant was the `user`/`ai` Honcho
peer aliases, not the Honcho containers themselves.**

**Rule:** When the user says "X doesn't exist" without specifying scope, ASK
which scope before acting. The blast radius of guessing wrong is restarting
an entire service. The blast radius of asking is one extra turn.

If the user has just made a direct change to a config file in the same turn
that the "doesn't exist" comment is about (e.g. `honcho.json`), the config
file is almost always the right scope — not the runtime service that uses it.

## "Run from here" / "main deploy code is at X" — verify which tree is actually running (2026-07-25)

When the user says "main deploy code is at `X:\path\to\root`" or "run from
here", do NOT assume the running service is using that path. There are
**two distinct risks** that look identical from the user's side:

1. **You're about to edit a stale tree.** The running service was started from
   a different copy of the source tree (e.g. OneDrive vs Desktop). Your edits
   land on disk, but the restarted process still loads the OLD code, because
   you're restarting from the updated tree but the actual service was
   started from the other one — or you restart from the wrong tree entirely.

2. **The user's "canonical" tree is incomplete.** A refactor snapshot may
   exist in `C:\Users\germi\Desktop\trading-system-overhaul-...\` with the
   intent of becoming the new home, but the running service is still on the
   older OneDrive tree. Editing the refactor tree doesn't bring it down —
   makes the refactor worse, not the running service.

**Real failure mode (2026-07-25 CT):** User said "main deploy code is at
`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23`". I edited one
subtree, restarted a Python process from there, and the server crashed on
`FileNotFoundError: 'C:\\Users\\germi\\Desktop\\hermes-bridge.py'` because
the slim tree contained a `hermes-bridge.py` reference in the server
source but no `hermes-bridge.py` file itself. The running service had
been coming from `C:\Users\germi\OneDrive\Desktop\fib-station-main\…` all
along. I had to restart FROM OneDrive to restore service, then delete the
bad edits from the slim tree.

**Diagnostic before any "run from here" task:**

```bash
# 1. Find which tree the running service was launched from
powershell -Command "Get-CimInstance Win32_Process -Filter 'Name=\"pythonw.exe\"' | Where-Object { \$_.CommandLine -match 'fib' } | Select-Object ProcessId, CommandLine | Format-Table -AutoSize -Wrap"
# Look at the server.py path in the CommandLine — that's the running tree.
```

**Rule:** Before "fixing the code" or "running from a new path", run the
`Get-CimInstance` command above and **verify which tree has the live
process**. Then either:

- Edit the running tree (the one whose path appears in CommandLine).
- OR, if the user wants to switch to a new tree, confirm the new tree has
  ALL the dependencies (every module the server imports, every file
  the source hardcodes by relative path). Test starting it before treating
  it as production.

**Fib Station-specific multi-checkout pitfall (2026-09-24):** Fib Station has THREE checkouts on one machine:
- `trading-system-overhaul-2026-07-23` — **the running system** (branch `feat/ui-hardening-premium`, SHA `8208c8e`)
- `fibstation-equities` — migration target (branch `fix/central-passive-cron-removal`, SHA `510c6fd`)
- `fibstation-fly` — Fly migration target (branch `feat/fly-backend`, SHA `694fe83`)

The running checkout has ALL modules (including the `overseer/` package with 22 modules). The migration target `fibstation-equities` has an EMPTY `overseer/` package. **Never audit the migration target and declare the system broken.** Find the running PID first (`netstat -ano | findstr :5000`), then check its CommandLine.

## `PROJECT_ROOT = parents[1]` resolves one level up from the script (2026-07-25)

**Symptom**: Server crashes on startup with
`FileNotFoundError: 'C:\\Users\\germi\\Desktop\\hermes-bridge.py'` even
though the script is being launched from `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\`.

**Root cause**: The server's `PROJECT_ROOT` is computed as:
```python
PROJECT_ROOT = Path(os.environ.get("FIB_STATION_ROOT", Path(__file__).resolve().parents[1])).resolve()
```
`parents[1]` is one level **above** the script. If the script is at
`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\windows_fib_station_server.py`,
then `PROJECT_ROOT = C:\Users\germi\Desktop\`. The next line tries to load
`PROJECT_ROOT / "hermes-bridge.py"` — which doesn't exist there. The
running tree (OneDrive) has the script at `…\fib-station-main\scripts\windows_fib_station_server.py`,
so `PROJECT_ROOT = …\fib-station-main`, where `hermes-bridge.py` lives.

**Fix**: Either:
1. Set `FIB_STATION_ROOT` env var to the directory containing `hermes-bridge.py`
   before launching:
   ```bash
   FIB_STATION_ROOT="C:\Users\germi\OneDrive\Desktop\fib-station-main" pythonw windows_fib_station_server.py
   ```
2. Or move the script up one level so `parents[1]` resolves correctly.
   (Synchronize the directory structure with the `parents[1]` assumption.)
3. Or change the script to use `parents[0]` (the script's own dir) and
   `sys.path.insert(0, ...)` explicitly — eliminates the implicit `parents[1]` dependency.

**Why it's silent**: The script imports `from bridge.market_stream import
MarketStreamEngine` cleanly because `bridge/` is at `parents[0]` and
`sys.path` includes `PROJECT_ROOT`. The crash happens at the bridge load
step (line 311 in `windows_fib_station_server.py`), which is the LAST
import — after all the easy imports have succeeded. The agent sees
`from bridge.X import Y` succeed and assumes the server is healthy.

**The lesson: `cwd` ≠ `sys.path`.** `subprocess.Popen(..., cwd=root)` sets the
child process's working directory. Python's `sys.path` does NOT
automatically include `cwd`. The script either uses `sys.path.insert(0, ...)`
explicitly at module level, or relies on `Path(__file__).resolve().parents[N]`
math. When you change which tree you launch from, BOTH the cwd AND the
`__file__` resolution change. The script's "where do I look for files"
math can land in a completely different directory.

**Verification**: after launching a new server, immediately
`curl http://127.0.0.1:PORT/api/health` AND `tail -50 <log_file>` to
confirm both the port is up AND the loader didn't crash on a missing
file. A 200 on `/api/health` does NOT mean the bridge loaded — the
health endpoint can respond before the bridge loads.

See `references/two-tree-fib-deploy-2026-07-25.md` for the full
incident transcript.

## Honcho v3 Conclusions Write-Path Failure (server-side bug)

If `honcho_conclude` returns "Failed to save conclusion" repeatedly, this is most likely a **server-side HTTP 500 bug**, not your schema. The Honcho v3 API has two distinct failure modes that look identical from the agent's side. See `references/honcho-v3-conclusions-bug.md` for the full HTTP trace, peer-id layout, and diagnostic sequence. The short version:

- The conclusions POST requires `{observer_id, observed_id, content}` — the tool's "user"/"ai" aliases don't exist as real peers in the `hermes` workspace
- Even with correct peer IDs (`hermes`/`germ`), the endpoint returns `HTTP 500 {"detail": "An unexpected error occurred"}`
- Until fixed upstream, **file-based memory is the authoritative write path** (SOUL.md, context-notes.md, shared-notes.md, personal.md, MEMORY.md)
- Do NOT spend more than 2 retries on `honcho_conclude` — switch to file-based memory after that

## Upstream: Docker Desktop Itself Is Down (Session 2026-07-21 20:00 CT)

**Symptom that masks this:** `docker ps` returns `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running`. Honcho tools return "session could not be initialized". User-facing ports (8000, 20128) are silent. `honcho_profile` / `honcho_context` fail.

**The cause is one level upstream of the Honcho stack:** the Windows service `com.docker.service` is stopped. Docker Desktop the app may show as running in Task Manager (6 processes), but the actual daemon that holds the named pipe is `com.docker.service` — and on a clean boot it stays `Stopped` because the service is set to `StartType=Manual`, not `Automatic`. Containers from a prior Docker Desktop run appear "gone" because the daemon they were managed by is gone.

**Diagnostic sequence (run BEFORE assuming containers need recreating):**

```powershell
# 1. Confirm Docker service state, not just the app
Get-Service com.docker.service | Select-Object Name, Status, StartType
# Expected healthy: Status=Running, StartType=Manual (or Automatic)
# Expected broken:   Status=Stopped, StartType=Manual

# 2. Confirm Docker Desktop app is actually up (it often is, even when service is down)
Get-Process 'Docker Desktop' -ErrorAction SilentlyContinue | Select-Object Id
# If app is up but service is down, the user logged in but the daemon never started.
```

**Fix (one command, idempotent):**

```powershell
Start-Service com.docker.service
Start-Sleep -Seconds 15    # daemon needs ~10-15s to come up after start
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
# All previously-running containers restart automatically (they have --restart unless-stopped)
```

**Why this is a class-level pitfall, not a one-time fix:** `StartType=Manual` is the default for `com.docker.service` after a fresh Docker Desktop install. Every clean reboot, every time Docker Desktop crashes hard, every time the user signs out and back in, this can recur. Permanent fix:

```powershell
Set-Service com.docker.service -StartupType Automatic
# Now the daemon starts at boot, before the user logs in.
```

**Verification after fix:**

```bash
curl http://localhost:8000/health    # Honcho API back
curl http://localhost:20128/health  # OmniRoute back (Note: OmniRoute has no /health route — returns 404 on Next.js UI; use `docker ps --filter name=omniroute` and check "Up X (healthy)")
```

**Don't mistake this for the Honcho stack crashing.** If `com.docker.service` is `Running` but the 4 Honcho containers are `Exited`, that's a different problem (covered below). The two failure modes look identical from the agent's side — Honcho tools fail, ports silent — but require different fixes.

## Cascading Boot Pattern (Session 2026-07-21)

When bringing up a multi-service stack on a fresh boot, **never start everything in parallel.** Each service depends on the previous one. Parallel start = port conflicts, race conditions, log noise.

**Cascade order (verified pattern for Hermes on Windows):**

```
Logon trigger → Task Scheduler
   1. Wait for Docker daemon (poll com.docker.service status)
   2. Wait for Honcho :8000 healthy (up to 60s)
   3. Start bridge sidecar on its port (background, log to %LOCALAPPDATA%)
   4. Wait for bridge port healthy (up to 30s)
   5. Start user-facing service on its port (background)
   6. Wait for user-facing port healthy (up to 30s)
   7. Open browser
```

Each step **waits for the previous to be healthy before starting the next.** Total boot: 45-90s typical, 120s timeout. No parallel spawning.

**Why sequential, not parallel:**
- Docker daemon needs ~15s after `Start-Service` to be ready
- Honcho deriver needs API + redis + database to be up before it can process
- Bridge sidecar needs Honcho to answer `/health` before it can proxy
- User-facing service needs bridge up before its `/api/hermes/*` calls work
- If any link breaks, fail-fast with a visible log entry — don't silently retry forever

**Reference implementation:** see `references/cascading-boot-template.md` for the full `boot_cascade.cmd` script (cmd.exe, NOT PowerShell — faster cold start, fewer dependencies, no `$var` expansion issues) and the `register_cascade_task.ps1` Task Scheduler registration snippet.

**Cascade-aware diagnostic sequence:** when a service is down, walk the cascade backward:
- User-facing port down? → check bridge
- Bridge down? → check Honcho
- Honcho down? → check Docker daemon (most common cause)
- Docker daemon down? → start it (StartType=Manual issue above)

This is faster than checking every service independently.

## Honcho Docker Stack Health Check

The 4-container stack (`germi-api-1`, `germi-deriver-1`, `germi-redis-1`, `germi-database-1`) can crash independently. Container names use the project prefix, not "honcho" — `docker ps -a | grep api`, do not `grep honcho`.

```bash
docker ps -a --format '{{.Names}}|{{.Status}}' | grep germi
```
Start crashed ones in dependency order: redis → database → deriver → api.

```bash
docker start germi-redis-1 && sleep 2
docker start germi-database-1 && sleep 3
docker start germi-deriver-1 && sleep 3
docker start germi-api-1
```

Verify:
```bash
curl http://127.0.0.1:8000/health    # should be {"status":"ok"}
docker logs germi-deriver-1 --tail 20 | grep -E "Starting deriver|AuthenticationError"
```
**⚠️ The `/health` endpoint only confirms the FastAPI process is alive.** It does NOT check whether PostgreSQL or Redis are reachable. After an unclean shutdown, the API container auto-restarts (`--restart unless-stopped`) and reports healthy, while database/redis stay Exited. Honcho tool calls (`honcho_context`, `honcho_profile`) will return `{"error": "Honcho session could not be initialized."}` in this state — the error is NOT an API-down signal, it's a database-unreachable signal. Always verify all 4 containers with `docker ps -a`, not just the API health endpoint.
If deriver logs show `tenacity.RetryError: AuthenticationError`, the deriver's LLM key is bad. Fix that before any conclusions writes will land.

### Honcho API lost its network + port binding → recreate, don't `docker start` (2026-08-26)

Distinct from "container Exited": the API container can be **Running** but on **no Docker network** and with **port not published**. `docker start` CANNOT fix a missing network or port binding — you must recreate with `docker run`.

**Symptoms (all three together = this failure mode):**
- `docker logs germi-api-1` → `StartupValidationError: ... failed to resolve host 'database'`
- `docker inspect germi-api-1` → `Networks: {}` (empty) and `Ports: {"8000/tcp":[]}` (no `HostPort`)
- `curl http://127.0.0.1:8000/health` → refused/empty even though `docker ps` shows `Up`

**Root cause:** a prior session recreated the container without `--network honcho_default` and without `-p 8000:8000` (or with only `--expose 8000`).

**The `database`/`redis` hostnames resolve via network ALIASES.** Containers are named `germi-database-1` / `germi-redis-1` but carry aliases `database` / `redis` on `honcho_default`. So the api + deriver MUST be attached to `honcho_default` to resolve those names — being on `bridge` (default) or no network = DNS failure. Verify aliases: `docker inspect germi-database-1 --format '{{range $k,$v := .NetworkSettings.Networks}}{{range $v.Aliases}}{{.}}{{end}}{{end}}'`.

**Recreate recipe** (full env block in `C:\Users\germi\AppData\Local\hermes\references\honcho-docker-run-commands.md`):
```bash
docker stop germi-api-1 && docker rm germi-api-1
# reuse the existing OpenRouter key from the OLD container env (sk-or-v1…, 73 chars)
OR=$(docker inspect germi-api-1 --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null | grep '^LLM_OPENAI_API_KEY=' | cut -d= -f2-)
docker run -d --name germi-api-1 --restart unless-stopped \
  -p 8000:8000 --network honcho_default \
  -e LLM_OPENAI_API_KEY="$OR" -e LLM_OPENAI_COMPATIBLE_API_KEY="$OR" \
  -e LLM_OPENAI_BASE_URL="https://openrouter.ai/api/v1" \
  -e LLM_EMBEDDING_MODEL="openai/text-embedding-3-small" \
  -e LLM_EMBEDDING_BASE_URL="https://openrouter.ai/api/v1" \
  -e EMBEDDING__VECTOR_DIMENSIONS=1536 \
  -e EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL="https://openrouter.ai/api/v1" \
  honcho-api:latest
curl http://127.0.0.1:8000/health   # → {"status":"ok"}
```

**Port-conflict gotcha:** before recreating on :8000, confirm nothing else squats it. `docker ps --format '{{.Names}}\t{{.Ports}}' | grep 8000` + `netstat -ano | grep :8000 | grep LISTENING`. On this host `agent-os` was bound to host :8000, silently blocking the api. Move the squatter to a free port FIRST (e.g. recreate `agent-os` on `:8001`), then recreate the api on `:8000`.

## WSL Native > Docker > Windows Containers (Linux-native service decision tree)

When a service (Honcho, Postgres, Redis, Python stack) has a working Linux upstream, **prefer WSL2 native processes over Docker containers over Windows containers.** The order, from most to least efficient on this host:

| Path | Pros | Cons | When to use |
|---|---|---|---|
| **WSL2 native** | No daemon, no image overhead, no port-bridge surprises, direct `apt install`, source code lives on Windows filesystem via `/mnt/c`, fastest cold start, no Docker daemon death | Per-distro `systemd` quirks, must use `wsl -d Ubuntu -e bash -c "..."` from MSYS | Service has working Linux upstream, no Windows-only requirement, you have WSL2 enabled |
| **Docker containers** | Same compose file, ephemeral, easy reset, isolated | Daemon can die (manual StartType), 2GB+ image cache, port bridge through WSL2 VM, one more failure mode | Service needs specific Linux stack, no WSL, or you need fast reset/recreate |
| **Windows containers** | Same Docker CLI, "feels native" | Redis/Postgres images Linux-only, Honcho source Linux-only, port-isolation weak, Hyper-V isolation = double memory cost | Service is already Windows-only (rare for AI stack) |

**Real example (2026-07-21 20:30 CT):** User asked for "windows containers over docker" while running Honcho. Honcho is Linux-only upstream (Python 3.13-slim-bookworm base, Debian). I almost committed to a Windows-container rebuild (would have failed — Honcho's `turbopuffer`/`lancedb`/`pyarrow` deps have no Windows wheels). User then said "i have wsl" — pivoted to WSL2 Ubuntu 24.04. `apt install postgresql-16 postgresql-16-pgvector redis-server`, `uv sync` the Honcho source, run `uv run fastapi dev src/main.py` directly. No rebuild, no daemon, no Linux-on-Windows overhead.

**Diagnostic before choosing path — ask 2 questions:**

1. Does the service have working Linux upstream? (read the GitHub README's "Quick start" — Linux first = WSL2 is the answer)
2. Does the service have any Windows-only requirement? (COM, .NET Framework, Windows registry, IIS bindings — Honcho has none)

If both are "no" / "linux" → WSL2 native. If yes to "Windows-only" → Windows containers or native. If neither → you probably should not be running this service at all.

**For Honcho specifically:** WSL2 native is the right call. Sequence:

```bash
# 1. Install services in WSL
wsl -d Ubuntu -e bash -c "sudo apt-get update -qq && \
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
    postgresql postgresql-contrib postgresql-16-pgvector \
    redis-server git build-essential"

# 2. Install uv
wsl -d Ubuntu -e bash -c "curl -LsSf https://astral.sh/uv/install.sh | sh"

# 3. Clone Honcho to Windows filesystem (so source + data persist)
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop && \
  git clone https://github.com/plastic-labs/honcho.git"

# 4. Write .env pointing at 127.0.0.1 (loopback inside WSL, NOT 0.0.0.0)
# DB_CONNECTION_URI=postgresql+psycopg://honcho:honcho@127.0.0.1:5432/honcho
# CACHE_URL=redis://127.0.0.1:6379/0?suppress=true

# 5. Install + migrate + start (background)
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop/honcho && \
  export PATH=\$HOME/.local/bin:\$PATH && \
  uv sync && \
  uv run alembic upgrade head && \
  uv run fastapi dev src/main.py &  # API on :8000
  uv run python -m src.deriver &     # deriver worker
  wait"
```

**WSL port-bridge gotcha (session 2026-07-21):** WSL2 auto-forwards localhost ports to Windows since WSL 0.16+. So if Honcho API listens on `127.0.0.1:8000` inside WSL, Windows can hit it via `127.0.0.1:8000`. No `localhostForwarding` config needed in most cases. If broken, verify with `.wslconfig` (`[wsl2] localhostForwarding=true`) and `wsl --shutdown` then restart.

**Reflex: if user says "use X container" and the service is Linux-only — ASK if they have WSL before committing to a Windows-container rebuild.** A Windows-container rebuild for Honcho would have been 3+ hours of dead-end work.

## PowerShell in MSYS bash: the `$` escape trap (session 2026-07-21)

Hermes terminal runs MSYS bash. PowerShell's `$_`, `$task`, `$t`, etc. get consumed by bash variable expansion before PowerShell ever sees them. **Symptom:** terminal tool returns 60K+ char error dump where bash substituted `/c/Users/germi.ProcessName` (etc.) for `$_`, PowerShell tries to run `/c/Users/germi.ProcessName` as a command, fails, prints a wall of "term not recognized" errors.

**Rule:** Never inline PowerShell in a `terminal()` call. Two safe patterns:

1. **Write the script to a file, run with `powershell.exe`:**
   ```bash
   cat > /tmp/check.ps1 <<'EOF'
   Get-Process | Where-Object { $_.ProcessName -like '*hermes*' } | \
     Select-Object Id, ProcessName, WorkingSet | Format-Table -AutoSize
   EOF
   powershell.exe -ExecutionPolicy Bypass -NoProfile -File /tmp/check.ps1
   rm /tmp/check.ps1
   ```

2. **Escape the `$` as `\$` in single-line `powershell -Command` calls** (works in some cases but fragile — prefer the file approach):
   ```bash
   powershell.exe -ExecutionPolicy Bypass -NoProfile -Command "Get-Process | Where-Object { \$_.ProcessName -like '*hermes*' }"
   ```

**Detection:** if a `powershell -Command` call returns 30K+ chars of "term not recognized" errors all starting with `/c/Users/germi.<something>`, that's the `$` mangling. Stop, switch to the file approach.

**Note for the live system:** the `honcho_process_diagnostics` scripts under `C:/Users/germi/AppData/Local/hermes/scripts/` are pre-written `.ps1` files invoked via the file pattern. They are safe. The trap only fires when you write PowerShell inline in a `terminal()` call. Don't.

## Desktop App Slowness: SQLite state.db Bloat

**Symptom:** The Hermes desktop app is slow to start, slow to respond, or consumes excessive RAM. Task Manager shows high memory usage even when idle.

**Root cause:** The root `state.db` (SQLite) grows unbounded as sessions and messages accumulate. On this machine it reached 3.4 GB with 10,297 sessions and 138,134 messages. The desktop app loads this database on startup and maintains FTS indexes in memory — a 3.4 GB database with 871K pages causes significant startup delay and memory pressure.

**Diagnostic:**
```python
import sqlite3, os
db_path = os.path.expanduser("~/AppData/Local/hermes/state.db")
print(f"size: {os.path.getsize(db_path)/1024/1024:.1f} MB")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute("PRAGMA page_count")
pages = cursor.fetchone()[0]
cursor.execute("PRAGMA freelist_count")
free = cursor.fetchone()[0]
print(f"pages: {pages}, free: {free} ({free/pages*100:.1f}%)")
conn.close()
```
If free pages > 30% of total, VACUUM will reclaim significant space.

**Fix:**
```python
import sqlite3
conn = sqlite3.connect(db_path)
conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")  # Merge WAL into main DB
conn.execute("VACUUM")  # Reclaim free pages
conn.close()
```
VACUUM rebuilds the database file, removing free pages. On a 3.4 GB DB with 42.5% free pages, this reclaimed 1.4 GB.

**Also check:**
- `sessions/` directory — 3,000+ request_dump JSON files can accumulate (1.5 GB+). Prune files older than 7 days.
- `chrome-debug/` — browser cache can grow to 674 MB. Safe to delete entirely.
- `archive/ledger/` — old daily SQLite rotations. Prune rotations older than 3 days.
- `trade_log/ledger.sqlite3-wal` — uncheckpointed WAL file. Run `PRAGMA wal_checkpoint(TRUNCATE)`.

**Prevention:** Schedule a monthly disk hygiene cron job that runs VACUUM on state.db and prunes old session dumps. See `cron-scripting-patterns` → "Disk Hygiene Automation".

## cua-driver "Connection closed" while doctor says healthy (2026-08-30)

**Symptom:** every `computer_use` call (`list_apps`, `capture`) returns `{"error": "... failed: Connection closed"}` while `hermes computer-use doctor` reports `✅ session_active: MCP session is active` and `ax_capability` / `screen_capture_capability` OK.

**Root cause:** the app/gateway-side MCP channel to the cua-driver subprocess is stale/orphaned — the driver's parent PID died. Evidence: `Get-CimInstance Win32_Process -Filter 'ProcessId=<pid>'` shows `ParentProcessId` pointing at a PID that no longer exists. The driver is elevated, so `taskkill /PID <pid> /F` and `Stop-Process -Force` fail with **Access is denied** (blank ExecutablePath/CommandLine = elevated).

**Critical distinction:** `doctor` spawns its OWN fresh connection, so it passes even when the live in-session channel is dead. A passing doctor is NOT evidence the interactive channel works.

**Fix (no PID kill needed):**
- **Fresh sessions spawn their own driver.** A `cronjob run` (or any new agent session) connects fine — the CentralReach cron's fresh session saw Chrome windows while the interactive session was 100% dead.
- Within a wedged session, do not loop retrying `computer_use` — the channel will not self-heal mid-session.
- If desktop control is needed NOW in the wedged session, trigger the work through a cron `run` or a new delegated session instead of restarting the whole desktop app.
- The stale driver can be left running or cleaned at desktop-app restart; it is an MCP helper, never the gateway. Do NOT escalate to killing Hermes stack PIDs over it.
- `cua-driver.EXE` shares space with Codex/ChatGPT's own cua-node (the ChatGPT.exe CommandLine shows `CODEX_MCP_NODE_PATH ... cua_node`). Multiple `cua-driver.exe` rows in Task Manager / window lists are expected when both Hermes and Codex run computer-use — identify the Hermes one by its orphaned parent PID (dead parent = stale, safe to ignore) vs the one under the live app parent.

## Gateway down silently disables cron firing (2026-08-30)

**Symptom:** `cronjob list` returns `"gateway_running": false` with warning "these jobs are saved but will NOT fire until the gateway is started (hermes gateway install / hermes gateway start)." Jobs still show `state: scheduled`, `next_run_at` in the future — scheduling itself does NOT guarantee firing.

**Root cause on this host:** Task Scheduler `Hermes_Gateway` ran and crash-exited (`Last Run Result: -1073741510` = 0xC000013A, CTRL_C/terminated), leaving no gateway PID. The scheduled tasks were saved, but nothing was alive to fire them.

**Diagnosis:**
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent && ./venv/Scripts/hermes.exe gateway status
# "✗ No gateway process detected" + Last Run Result -1073741510 = dead gateway
```

**Fix (detached start — in-place `hermes gateway start` from inside the gateway is blocked):**
```bash
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath 'C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe' -ArgumentList 'gateway','start' -WindowStyle Hidden"
sleep 15
./venv/Scripts/hermes.exe gateway status   # expect "✓ Gateway process running (PID: ...)"
cronjob list                                # expect gateway_running: true
```

**Rule:** after creating/updating any cron and before trusting a `next_run_at`, confirm `gateway_running: true` in `cronjob list`. A scheduled-but-not-firing job looks identical in the job table — only the gateway flag distinguishes them.

## Gateway Startup & Telegram Verification

When the gateway is down and Telegram isn't delivering, the fix is to restart the gateway with the Telegram config enabled. The gateway process is `hermes.exe → venv python → uv python` (the 3-level chain is BY DESIGN).

**Restart sequence:**
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent
python hermes gateway start
sleep 15  # wait for Telegram channel discovery
python hermes send --list telegram  # should show 98+ channels
python hermes send --to telegram:8219703246 "✅ Gateway restarted, Telegram connected"
```

**Verify the gateway is actually running:**
```bash
python hermes gateway status  # shows PID + Scheduled Task status
```

**Note:** `python hermes gateway status` may report a stale PID if the gateway process died. Always cross-check with `ps` or `Get-CimInstance Win32_Process -Filter "ProcessId=<PID>"`.

This skill is about **diagnostic discipline**, not about specific service recipes. The "how to start Fib Station" or "how to configure Moomoo OpenD" details belong in their respective service-specific skills (e.g. `fib-station-dashboard`, `moomooapi`). Keep this skill focused on the safe-diagnosis-before-action pattern.

## Expected Process Counts (so you know "normal" vs "leak")

The user regularly sees "too many Hermes processes" and asks why. Here are the
**expected** counts for a healthy system, so you can distinguish normal from a
leak at a glance, and have the right answer ready.

### Hermes Desktop App (Electron) — 5-6 processes

The Hermes desktop app (`Hermes.exe`) is an Electron application. Like VS Code,
Discord, or Slack, it runs a multi-process architecture:

```
Hermes.exe  (PID 856)    111MB  — Main window / main process
  ├─ Hermes.exe  (7848)  107MB  — GPU process  (--type=gpu-process)
  ├─ Hermes.exe  (12304)  49MB  — Network service (--type=utility, network.mojom.NetworkService)
  ├─ Hermes.exe  (14296) 375MB  — Renderer (--type=renderer, renders the UI)
  └─ Hermes.exe  (7064)   80MB  — Audio service (--type=utility, audio.mojom.AudioService)
```

**Total: 5 processes, ~722MB across all.** When `tasklist` shows 5-6 `Hermes.exe`
entries, that is NORMAL. The correct answer when asked:

> *"The desktop app is Electron — like VS Code or Discord. Main + GPU + network
> + renderer + audio. There's only ONE gateway underneath."*

### Gateway Chain — 1 gateway, 3 PIDs

The 3-level launcher chain produces 3 python rows:

```
hermes.exe  (13068)   4.5MB  — Launcher binary
  └─ venv\python.exe  (3200)  4MB  — Venv wrapper
      └─ uv python.exe  (11260) 203MB  — Actual gateway
```

Only the deepest PID (203MB, active CPU) is the live gateway. The two parents
are bootstrap wrappers.

### MCP Server Process Signatures (2026-08-05) + the `mcp-stderr.log` check

When the user points at Task Manager and says "there are a bunch of processes"
or "it's the ruflo daemon / scripts from hermes", they're often looking at the
**MCP server children**, which are all legit and expected. Identify them by
process signature, not by count:

| Task Manager row | What it is |
|---|---|
| `uvx.exe` (small, ~5MB) with `--with mcp<2.0.0 mcp-server-time` in cmdline | A **stdio MCP server run via uvx** (e.g. mcp-time). One per uvx-based stdio server. |
| `python.exe` under `...\AppData\Local\uv\cache\archive-v0\...\Scripts\` (2 rows: parent + child) | **Ruflo / claude-flow-mcp children** (Node-less python wrapper pair). "2 python rows" here IS normal. |
| `python -m hermes_cli.main serve` (venv) + a second `-m hermes_cli.main ser...` (uv python) | The **gateway serve chain** (venv → uv child). Normal, by design. |
| `Hermes.exe` × 5-6 | Electron desktop app (main/GPU/network/renderer/audio), NOT processes to kill. |

**How to get real command lines (not guess from `tasklist`):** `tasklist` shows
names+memory only. To see what a PID actually is, pull the command line — write
the PowerShell to a `.ps1` file and run it (inline PS in `terminal()` gets the
`$_` mangled by bash):

```powershell
Get-CimInstance Win32_Process -Filter "Name like '%python%' or Name like '%node%' or Name like '%uvx%' or Name like '%npx%'" | Select-Object ProcessId,Name,CommandLine | Format-Table -AutoSize -Wrap
```

**The authoritative "is this MCP server actually loading" check** is the MCP
stderr log, not the process tree: `tail -50
C:\Users\germi\AppData\Local\hermes\logs\mcp-stderr.log`. It logs each spawn:

```
===== [TS] starting MCP server 'mcp-time' =====   ← clean boot = no line after it
===== [TS] starting MCP server 'ruflo' =====
[claude-flow-mcp] INFO ... Starting in stdio mode   ← ruflo healthy
```

A server that **failed to load** leaves an error line right after its `starting`
header there (e.g. this session's `python.EXE: No module named copilotkit_mcp`
— that is exactly how a phantom MCP entry surfaces). So when a user says "check
the logs" after pointing at processes: tail `mcp-stderr.log`, confirm each
`starting <name>` header is followed by a clean spawn, and match each PID's
command line to a named server. Only then decide it's healthy.

### What to Say to the User

| They see | It is | Answer |
|---|---|---|
| 5 Hermes.exe | Electron children | "Normal. Main + GPU + network + renderer + audio." |
| 3 python.exe | 1 gateway chain | "Normal. Binary → venv → uv. One gateway." |
| 50-70 total | Full stack | "Normal. MCP + Docker + scripts add up." |

### When Counts Are Actually Wrong

| Symptom | Cause | Fix |
|---|---|---|
| Hermes.exe growing over hours | Renderer leak | Close + reopen desktop app |
| python.exe growing 3→6→9 | MCP orphans from gateway restart | Kill MCP python PIDs, restart gateway |
| node.exe 5→30+ | Ruflo daemon spawn | Kill daemon, restart with TTL |
| Docker >20 containers | Leftover images | `docker ps -a`, prune |

## Buzz Desktop (Tauri) Launch Pattern (2026-08-05)

When launching the Buzz Desktop Tauri app on Windows, the `beforeDevCommand` in tauri.conf.json uses `exec ./node_modules/.bin/vite` which does NOT work on Windows cmd.exe. The fix is to set `beforeDevCommand` to an empty string and launch Vite separately:

```bash
# 1. Start Vite dev server manually
cd /c/Users/germi/buzz/desktop
export PATH="$(cygpath -u "$APPDATA")/npm:/c/Users/germi/.cargo/bin:$PATH"
source ../scripts/instance-env.sh 2>&1 | grep -v "swift"
BUZZ_VITE_PORT=40318 pnpm exec vite --port 40318 --strictPort

# 2. In a separate terminal, launch Tauri with empty beforeDevCommand
export BUZZ_RELAY_URL="ws://localhost:3000"
BUZZ_TAURI_CONFIG='{"build":{"devUrl":"http://localhost:40318","beforeDevCommand":""},"identifier":"xyz.block.buzz.app.dev","productName":"Buzz Dev"}'
pnpm exec tauri dev --config "$BUZZ_TAURI_CONFIG"
```

**Key gotchas:**
- `instance-env.sh` outputs `swift: command not found` — filter with `grep -v "swift"` or ignore it (harmless)
- The Tauri build compiles native Rust sidecars (buzz-relay, buzz-acp, buzz-agent, buzz-dev-mcp) — first build takes ~6 minutes, subsequent builds are fast (incremental)
- Sidecar binaries must exist in `desktop/src-tauri/binaries/` with the naming pattern `<name>-<target>.exe` (e.g., `buzz-relay-x86_64-pc-windows-msvc.exe`)
- If sidecars are missing, build them: `cargo build -p buzz-cli -p buzz-acp -p buzz-agent -p buzz-dev-mcp` then copy to the binaries directory
- The relay can also be started standalone: `./target/debug/buzz-relay` (listens on 0.0.0.0:3000, health on 8080, metrics on 9102)
- Windows Defender may block `buzz-relay.exe` on first run — allow it through the firewall dialog

## Gateway lifecycle commands are BLOCKED from inside the gateway (2026-08-04)

`hermes gateway stop / start / restart` are refused when run from within the
gateway's own process tree — the lifecycle guard blocks them because SIGTERM
propagates to children and would kill the very command issuing the restart:

```
Blocked: command or referenced script cannot restart or stop the gateway from
inside the gateway process. Run `hermes gateway restart` from a separate shell
outside the running gateway.
```

**Do not retry it in-place.** Two more gotchas that make it worse:

- The guard can also crash-loop with `ValueError: open: embedded null character
  in path` while parsing a command that references a long venv script path
  (`.../hermes-agent/venv/Scripts/...`). This is the guard's parser, not your
  command — don't take it as a sign your command was a problem.
- Launching a detached restart via `cmd`/`bash` from inside the gateway still
  inherits the block if the text `gateway restart` is in the command being
  inspected.

**Working pattern — fire it detached, outside the gateway's process tree:**

```powershell
# 1. write a launcher .ps1 (NOT inline PS in terminal(); bash mangles $_)
Start-Sleep -Seconds 3
Start-Process -FilePath "C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe" \
  -ArgumentList "gateway","restart" -WindowStyle Hidden \
  -RedirectStandardOutput "...\gw_out.log" -RedirectStandardError "...\gw_err.log"

# 2. launch it via a fully separate PowerShell (not a child of the gateway)
powershell.exe -ExecutionPolicy Bypass -NoProfile -Command "Start-Process powershell.exe -ArgumentList '-ExecutionPolicy','Bypass','-NoProfile','-File','<abs path to .ps1>' -WindowStyle Hidden"
```

Then verify with a **new turn's** `gateway_state.json` / `netstat` / `Get-Process`,
not from the killed session. If the detached restart silently no-ops (empty
logs), start directly: `python hermes gateway start` is blocked in-place, so go
through the detached launcher again rather than editing the guard.

## Embedded CopilotRuntime Integration (2026-08-05)

The CopilotRuntime (port 3001, a2ui-bridge) is now embedded inside the Fib Station Python server. It runs as a child Node.js process spawned by `windows_fib_station_server.py` and is proxied through the same HTTP socket (port 5000). No separate port is exposed.

### Key facts:
- `_COPILOT_NODE_CMD = ["node", ".../copilot-runtime/server.mjs"]` — launched as subprocess.Popen
- `_start_copilot_node()` / `_stop_copilot_node()` manage the lifecycle
- `/a2ui-bridge.html` route serves the A2UI bundle directly from the Python server
- `_emit_a2ui_surfaces()` forwards events to the node process via stdin JSON lines
- The child process is cleanly terminated on server shutdown
- `start-fib-station.ps1` no longer needs to launch a separate Node process for CopilotRuntime

### Verification:
1. Open `http://127.0.0.1:5000/a2ui-bridge.html` — UI loads, no port 3001 traffic in DevTools
2. Console shows `[FibStation] Copilot‑Runtime child process started (PID=...)` on first request
3. After Ctrl-C, no stray `node.exe` processes remain

### Architecture rule: Ruflo + CopilotKit live inside Fib Station (2026-08-05)
All WebSockets terminate in Fib Station — port `5001` WS fan-out is owned by the Fib Station process, not by any Hermes daemon. Ruflo + CopilotKit live INSIDE Fib Station; Hermes reaches Fib Station ONLY through the bridge (`hermes-bridge.py`, port 8081) — not via a gateway-spawned MCP or any other channel. To verify: `Get-NetTCPConnection -LocalPort 5001 -State Listen` → owning PID should be the Fib Station python. Hermes MCP config should have ruflo/copilotkit **disabled** (they're Fib's job), with only mcp-time/alphavantage etc. as gateway-native MCPs.

The user says "there's a ruflo daemon / 30 processes running" — first map **parent PIDs**, because there are two legitimately different Ruflo instances:

| Process | Parent | Verdict |
|---|---|---|
| `node.exe ...ruflo\bin\ruflo.js` with **parent = the Fib Station PID** | Fib Station (e.g. 5912/15240) | **Embedded Ruflo — correct.** Fib Station spawns `npx -y ruflo mcp start` as an in-process child and proxies its tools through `/mcp` with a `ruflo_` prefix. LEAVE IT. |
| `node.exe ...npm-cache\_npx\...\@claude-flow\cli\bin\cli.js` whose **parent PID is dead/already exited** | exited parent | **Orphan.** Leftover standalone gateway-spawned ruflo. Safe to kill. |
| `python.exe ...uv\cache\archive-v0\...\\Scripts\python.exe` (2 rows) | parent uvx | **mcp-server-time pair** (uvx launcher → child), NOT Ruflo. Normal. |

The check that separates them: `Get-CimInstance Win32_Process -Filter "ProcessId=N"` → read `ParentProcessId`. A ruflo whose parent is the live Fib Station is embedded and must NOT be killed; one whose parent already exited is the stray.

The user says "there's a ruflo daemon / 30 processes running" — first map
**parent PIDs**, because there are two legitimately different Ruflo instances:

| Process | Parent | Verdict |
|---|---|---|
| `node.exe ...ruflo\bin\ruflo.js` with **parent = the Fib Station PID** | Fib Station (e.g. 5912/15240) | **Embedded Ruflo — correct.** Fib Station spawns `npx -y ruflo mcp start` as an in-process child and proxies its tools through `/mcp` with a `ruflo_` prefix. LEAVE IT. |
| `node.exe ...npm-cache\_npx\...\@claude-flow\cli\bin\cli.js` whose **parent PID is dead/already exited** | exited parent | **Orphan.** Leftover standalone gateway-spawned ruflo. Safe to kill. |
| `python.exe ...uv\cache\archive-v0\...\Scripts\python.exe` (2 rows) | parent uvx | **mcp-server-time pair** (uvx launcher → child), NOT Ruflo. Normal. |

The check that separates them: `Get-CimInstance Win32_Process -Filter "ProcessId=N"` → read `ParentProcessId`. A ruflo whose parent is the live Fib Station is embedded and must NOT be killed; one whose parent already exited is the stray.

**Architecture rule the user wants (2026-08-04):** all WebSockets terminate in
Fib Station — port `5001` WS fan-out is owned by the Fib Station process, not by
any Hermes daemon. Ruflo + CopilotKit live INSIDE Fib Station; Hermes reaches
Fib Station ONLY through the bridge (`hermes-bridge.py`, port 8081) — not via a
gateway-spawned MCP or any other channel. To verify: `Get-NetTCPConnection
-LocalPort 5001 -State Listen` → owning PID should be the Fib Station python.
Hermes MCP config should have ruflo/copilotkit **disabled** (they're Fib's job),
with only mcp-time/alphavantage etc. as gateway-native MCPs.

## Fib Station restart: fresh PID, independent readiness proof

For the Windows Fib Station recovery sequence, use `references/fib-station-verified-restart-and-readiness.md`.

The non-negotiable pattern is:

1. Discover the port-5000 owner **immediately before** the action and verify its command line points to the intended `windows_fib_station_server.py` tree.
2. Compile the edited source, then create a one-run restart helper scoped to that exact PID and project/script signature.
3. If the helper refuses because the PID changed or its literal command-line formatting differs, stop. Refresh ownership; do not loosen into a blanket `pythonw.exe` kill.
4. A launcher timeout or optimistic launcher message is not evidence. Independently verify the new PID owns `5000` and `5001`, then read `/api/health`, `/api/diagnostics/agents`, and `/api/smoke`.
5. During read-only broker-stop verification, normalize crypto symbols before joining positions with orders (`LINKUSD` and `LINK/USD` identify the same asset). Never mutate an order during that audit.

## Fib Station Stream Self-Heal Crash Loop (2026-08-30)

**Symptom:** `fib-station-server.err.log` fills with `[stream-self-heal] error: 'BrokerStreamSupervisor' object has no attribute 'restart_failed'` on every tick; server eventually crashes or supervisor parks. `/api/health` returns 000/timeout while `netstat` shows SYN_SENT but no LISTENING on 5000/5001/5002.

**Root cause:** `scripts/windows_fib_station_server.py:_stream_self_heal_loop` calls `BrokerStreamSupervisor.restart_failed()` but the class only had `restart(broker, stream)` and `restart_all()`. Missing aggregator = AttributeError every interval.

**Fix:** Add `restart_failed()` to `scripts/bridge/streams/supervisor.py` — restart every registered stream whose `status() != "live"`, return `{broker:stream: reason}` map, never crash the loop. Compile-check both files: `python -m py_compile scripts/bridge/streams/supervisor.py scripts/windows_fib_station_server.py`.

**Second crash loop in same session:** `scripts/fib-supervisor.ps1` still listed `desk-agent-alpaca-1/2` entries whose script `scripts/desk_agent.py` was deleted (archived). Supervisor tried 4x `"MISSING script - cannot start"` then parked. Fix: remove dead entries from `$services` array, keep only `fib-station` entry, note why with dated comment. Clear `logs/fib-supervisor.state.json` to unpark (`{"fib-station":{"restarts":0,"parked":false}}`) before relaunch via `scripts/start-fib-station.ps1`.

## Wedge vs crash: the log line decides the diagnosis

Before diagnosing a "crash loop", read `logs/fib-supervisor.log`:

- `[wedged] unhealthy but N process(es) alive for 3 cycles - killing` → the
  process was ALIVE and `/api/health` was starved (15 s timeout × 3). The
  supervisor is the killer; a restart just re-arms the cause (heavy periodic
  job runs at boot too). NOT a crash.
- `[dead] port X unhealthy, no process - relaunching` → the process exited on
  its own: Event Log 1000 (native) or `err.log` (traceback). The supervisor
  is the recoverer.
- `[grace] unhealthy, process alive (cycle k/3)` → a single failed probe;
  only 3 consecutive kill, reset by any `[ok]`.

Native AVs (`[dead]` + Event 1000, fault inside `python311.dll`) now have a
PROVEN root cause: the periodic `faulthandler.dump_traceback_later` dump
itself (timer thread walks frames without the GIL) — the call has been
removed; `faulthandler.enable` was kept (fatal-only, runs only after a fault
already occurred). Recurrence triage + the dump-file-autopsy proof method
live in `references/fib-station-native-crash-pattern-2026-08-24.md`; never
re-bisect protobuf/moomoo for this signature (both cleared).

Full recipe — live py-spy capture at failure time, heavy-job audit,
artifact-freshness gate repair, and the observation-window proof — in
`references/health-starvation-wedge-kill-loop.md`.

## Codex Desktop Concurrency (2026-08-30)

When the user says "wait for codex to finish" / "codex desktop app is making changes" and points at `ARCHITECTURE_VERIFICATION_2026-08-30.md`:

- Do NOT stage, commit, restart Fib Station, or delete files while Codex owns the worktree.
- Codex is rebuilding desk Workers (`desks/alpaca-*/cloudflare/`) and the server as paper-only, holding deployment until separately authorized. Its verification doc is the source of truth for what was rebuilt.
- Poll `ARCHITECTURE_VERIFICATION_2026-08-30.md` and `git status --short` read-only; do not mutate.
- Resume only after user says "proceed" or the verification doc's "Next implementation sequence" is explicitly authorized.

## Verification Checklist Before Any Process Action

Run this checklist before **any** process kill, restart, or repair:

- [ ] I have a process tree snapshot showing every Hermes-related PID
- [ ] I have a netstat output mapping every PID to its bound ports
- [ ] I have a gateway.log tail showing recent activity
- [ ] I have identified the live gateway PID (~178MB uv python)
- [ ] I have verified the live gateway is NOT what I'm about to kill
- [ ] I have a narrow-scope kill plan (specific port or process name, not blanket taskkill)
- [ ] I have a recovery plan if my action takes down something I didn't intend
- [ ] I have confirmed the SCOPE of the user's directive (data structure / runtime / config / whole stack) — if unclear, ask before acting

If any of those is unchecked, **stop and complete the diagnostic first**.

## Related: Memory Consolidation Pass (sibling skill)

When the user says "free up memory tool" or "consolidate, condense, export" and the system is in a clean state, defer to `memory-management-policy` skill §4 — it has the 3-pass workflow (inventory → compress-to-index → re-export to Desktop) and the full failure-mode catalog. Do NOT try to free memory by removing entries (that's the "we dont delete memory" anti-pattern captured in the same skill §1).

## Related Files

- `references/honcho-v3-conclusions-bug.md` — Honcho v3 conclusions POST API failure modes, peer-id layout, and workaround
- `references/dashboard-v3-deprecated.md` — Why port 8767 should NOT be brought up anymore
- `references/process-tree-examples.md` — Real captured process trees (good + bad) from 2026-07-21 audit
- `references/honcho-stack-recovery.md` — Full Docker recovery sequence for the 4-container stack
- `references/honcho-api-healthy-db-down-2026-07-26.md` — Reproduction of the API-healthy-but-DB-down false positive: `/health` returns OK while database/redis are Exited, Honcho tools fail with "session could not be initialized"
- `references/2026-07-21-false-start-honcho-removal.md` — Full incident transcript of the "no" interrupt that prompted the 4-scope table
- `references/cascading-boot-template.md` — Sequential cascading boot pattern (cmd.exe + Task Scheduler Logon trigger) for fresh boots
- `references/wsl-native-honcho-migration.md` — End-to-end recipe for moving Honcho from 4 Docker containers to WSL2 native processes (the user's preferred path)
- `references/wsl-startup-patterns.md` — WSL2 service startup pitfalls: nohup+venv PATH, export blocklist, import-time hang bisection, OneDrive sync delay
- `references/mcp-process-identification-2026-08-05.md` — MCP server process signatures (uvx stdio, ruflo/claude-flow children), cmdline retrieval via .ps1, and the `logs/mcp-stderr.log` health check
- `references/gateway-restart-and-ruflo-2026-08.md` — gateway lifecycle restart blocked in-process (detached-launch workaround), embedded-vs-orphan Ruflo parent-PID check, and the WS-centralize-in-Fib + bridge-only architecture rule
- `references/honcho-stale-context-injection.md` — When Honcho's auto-injected memory-context block is stale (from a prior session's snapshot), verify actual state via netstat/gateway status/curl before acting on it. Runtime state must never be trusted from the injected context.
- `references/copilotruntime-embedded-fib.md` — How CopilotRuntime was embedded into the Fib Station Python server (2026-08-05)
- `references/fib-station-native-crash-pattern-2026-08-24.md` — pythonw ACCESS_VIOLATION (Event 1000): PROVEN root cause (periodic faulthandler dump_traceback_later frame-walk race; call removed), dump-file-autopsy proof recipe, Event 1000/WER triage, cleared suspects, hex-PID attribution, HKCU minidump arming, supervisor parking
- `references/health-starvation-wedge-kill-loop.md` — wedge vs crash discrimination via supervisor log lines, live py-spy capture at failure time, artifact-freshness gate repair, observation-window proof
