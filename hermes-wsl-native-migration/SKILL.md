---
name: hermes-wsl-native-migration
description: Migrate Docker-based services to native WSL2 Ubuntu processes. Use when user wants to escape Docker overhead, or when Docker daemon is unreliable, or when services have Linux-only dependencies. Covers apt install, uv, systemd-or-background processes, port forwarding, and Task Scheduler persistence.
metadata:
  hermes:
    tags: [wsl, wsl2, native, docker-alternative, migration, honcho, postgres, redis]
    related_skills: [hermes-profile-admin, self-improving-agent, honcho]
---

# WSL2 Native Migration — Escape Docker

Migrate any Docker-based Linux service (Honcho, Postgres, Redis, generic Python web app) to native processes inside WSL2 Ubuntu. Same service, no Docker daemon, lower overhead, no daemon-death outages.

## When to Use

- User says "use windows containers" or "i have wsl" or "no more docker" or "native"
- Docker daemon is unreliable (recurring `com.docker.service` stopped, container "disappear" after reboot)
- Service has Linux-only dependencies (Honcho, pgvector, turbopuffer)
- Service is small enough to not need full container isolation

## When NOT to Use

- Service has Windows-specific code paths
- Service is heavy (Redis Cluster, Kafka) — containers give better isolation
- User only wants faster startup, not full escape from Docker

## Phase 1: Discovery (5 min)

**What to check before doing anything:**

1. `wsl --status` — WSL2 installed, default distro
2. `wsl -l -v` — which distros, what's running
3. `wsl -d Ubuntu -e bash -c "uname -a; cat /etc/os-release"` — confirm Ubuntu version
4. `netstat -ano | grep -E ":(<target_port>)" | grep LISTENING` — what's currently bound
5. **Check if service has Windows-specific paths** in config: e.g. Honcho's `docker-compose.yml` uses service names (`database`, `redis`) as hostnames — these won't resolve in WSL.

## Phase 2: Pre-flight in WSL (10-15 min)

```bash
# Update + install common deps (apt needs sudo)
wsl -d Ubuntu -e bash -c "sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postgresql postgresql-contrib redis-server git build-essential"

# Install uv (Python package manager, like pip but faster)
wsl -d Ubuntu -e bash -c "curl -LsSf https://astral.sh/uv/install.sh | sh"

# Verify
wsl -d Ubuntu -e bash -c "which psql redis-server git; psql --version; redis-server --version; export PATH=\$HOME/.local/bin:\$PATH; uv --version"
```

**Critical: WSL localhostForwarding is on by default in WSL2 0.16+** — no need to bind services to 0.0.0.0 or modify `.wslconfig`. Localhost ports auto-forward to Windows.

## Phase 3: Database Setup (if applicable)

```bash
# Start service (service command is WSL-idiomatic; NOT systemd in default WSL2)
wsl -d Ubuntu -e bash -c "sudo service postgresql start && sudo service redis-server start"

# Verify
wsl -d Ubuntu -e bash -c "sudo -u postgres psql -c 'SELECT version();' && redis-cli ping"
# Expected: PONG

# Create app user/db
wsl -d Ubuntu -e bash -c "sudo -u postgres psql -c \"CREATE USER <app> WITH PASSWORD '<pass>' SUPERUSER;\""
wsl -d Ubuntu -e bash -c "sudo -u postgres psql -c \"CREATE DATABASE <app> OWNER <app>;\""

# Install extensions (e.g. pgvector for Honcho)
wsl -d Ubuntu -e bash -c "sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postgresql-16-pgvector"
wsl -d Ubuntu -e bash -c "sudo -u postgres psql -d <app> -c \"CREATE EXTENSION IF NOT EXISTS vector;\""
```

**Pitfall: WSL2 PostgreSQL is `postgresql-16` package, NOT `postgresql`.** `apt-cache search postgresql` will show 14, 16, 17 — match the version to the extension package you need (e.g. `postgresql-16-pgvector`).

## Phase 4: Source Code Setup (5-10 min)

```bash
# Clone into Windows filesystem (preserved across WSL restarts, accessible from both)
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop && git clone <repo> <name>"

# Inside WSL, source lives at /mnt/c/Users/germi/OneDrive/Desktop/<name>/
# Use WSL/Linux path inside WSL scripts, NOT C:\... (Windows paths fail)
```

**Pitfall: Use `/mnt/c/Users/...` paths inside WSL, NOT `C:\Users\...`.** The Linux-style path is what Python/uv/postgres expect. MSYS-bash-isms on the Windows side don't help here.

## Phase 5: Stop Docker (BEFORE starting native)

```bash
# Critical: port collision if you don't stop Docker first
docker ps -a --format "table {{.Names}}\t{{.Status}}"
# Stop only the affected services (NOT unrelated stacks like OmniRoute)
docker stop <container1> <container2> ...
# Leave them — verify services work first, then docker rm later
```

## Phase 6: Configure & Build

```bash
# Create .env (or app config) with WSL-friendly values
# - Change docker service hostnames to 127.0.0.1 (or localhost)
# - API keys stay the same
# Example for Honcho:
#   DB_CONNECTION_URI=postgresql+psycopg://honcho:honcho@127.0.0.1:5432/honcho
#   CACHE_URL=redis://127.0.0.1:6379/0?suppress=true

# Install Python deps
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop/<app> && export PATH=\$HOME/.local/bin:\$PATH && uv sync"

# Run DB migrations
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop/<app> && uv run alembic upgrade head"
```

## Phase 7: Start Services (Background)

```bash
# Start API in background, log to file
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop/<app> && PATH=\$HOME/.local/bin:\$PATH nohup uv run fastapi dev src/main.py > /tmp/<app>-api.log 2>&1 &"

# Start worker process in background
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop/<app> && PATH=\$HOME/.local/bin:\$PATH nohup uv run python -m src.worker > /tmp/<app>-worker.log 2>&1 &"
```

**Verification:**
- `wsl -d Ubuntu -e bash -c "ss -tlnp | grep -E ':(5432|6379|8000) '"` — all 3 ports listening
- From Windows: `curl http://127.0.0.1:8000/health` — should return 200
- `tail -50 /tmp/<app>-api.log` — should show "Application startup complete" or similar

## Phase 8: Persistence (Task Scheduler)

WSL Ubuntu restarts when Windows reboots → postgres/redis/honcho die. Schedule auto-start at Logon:

```powershell
# PowerShell — write to .ps1 file first (never inline through MSYS bash)
$taskName = "Hermes_WSL_Honcho"
$action = New-ScheduledTaskAction -Execute "wsl.exe" -Argument "-d Ubuntu -u root -- bash -c `"service postgresql start && service redis-server start && cd /mnt/c/Users/germi/OneDrive/Desktop/honcho && PATH=\$HOME/.local/bin:\$PATH nohup uv run fastapi dev src/main.py > /tmp/honcho-api.log 2>&1 &`" -WorkingDirectory "C:\Users\germi\OneDrive\Desktop\honcho"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME -Delay "PT30S"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 0) -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Force
```

**Verification:** `Get-ScheduledTask -TaskName "Hermes_WSL_Honcho" | Select-Object TaskName, State` → Ready.

## Phase 9: Cleanup Docker (only after WSL stack proven)

```bash
docker rm <stopped-container-1> <stopped-container-2> ...
docker rmi <unused-image>
docker system prune -af --volumes  # reclaim 2-5GB
```

## Pitfalls

| Trap | Fix |
|------|-----|
| `apt install postgresql` → empty | Use `postgresql-16` (match extension package) |
| `uv sync` fails on `/mnt/c/...` with permission error | WSL has its own filesystem perms; use `/mnt/c/...` (Linux path) not `C:\...` |
| `service postgresql status` shows `postgresql.service could not be found` | WSL2 default = no systemd. Use `sudo service <name> start`, not `systemctl` |
| `uv` command not found after install | PATH not set. Always prepend: `export PATH=\$HOME/.local/bin:\$PATH` |
| Port collision (8000 still bound by Docker container) | `docker stop` BEFORE starting WSL services. Or use different port for one of them. |
| MSYS bash mangles `$_`, `${var}` in PowerShell | Write `.ps1` file, run with `powershell.exe -File`. Never inline PS through bash. |
| `curl http://127.0.0.1:8000` from Windows returns nothing | WSL2 localhostForwarding — wait 2-3s after starting service. If still broken, `wsl --shutdown` then restart. |
| Honcho config still points to `database:5432`, `redis:6379` (docker hostnames) | Edit .env to use `127.0.0.1` — Docker service names don't resolve in WSL. |
| Background `nohup` process dies when WSL session ends | Use Windows Task Scheduler with Logon trigger, NOT WSL systemd (often disabled). |

## Verification (end-to-end)

After migration, the canonical verification chain:

```bash
# 1. WSL services up
wsl -d Ubuntu -e bash -c "sudo service postgresql status && sudo service redis-server status"

# 2. App processes up
wsl -d Ubuntu -e bash -c "ps aux | grep -E '(fastapi|uvicorn|deriver|alembic)' | grep -v grep"

# 3. Ports listening in WSL
wsl -d Ubuntu -e bash -c "ss -tlnp | grep -E ':(5432|6379|8000) '"

# 4. From Windows: can hit the API
curl -s http://127.0.0.1:8000/health
# Expected: {"status":"ok",...}

# 5. End-to-end test (app-specific)
# e.g. for Honcho:
curl -s http://127.0.0.1:8000/v3/workspaces
# Or whatever the app's smoke test is
```

## Real-World Example: Honcho v3.0.6 (2026-07-21)

Migrated Honcho from 4 Docker containers (`germi-api-1`, `germi-deriver-1`, `germi-redis-1`, `germi-database-1`) to WSL2 native:

| Component | Docker (before) | WSL native (after) |
|-----------|----------------|-------------------|
| API (port 8000) | `germi-api-1` container | `uv run fastapi dev` in WSL |
| Deriver (background) | `germi-deriver-1` container | `uv run python -m src.deriver` in WSL |
| Postgres (port 5432) | `pgvector/pgvector:pg15` container | `postgresql-16` apt + `postgresql-16-pgvector` |
| Redis (port 6379) | `redis:8.2` container | `redis-server 7.0.15` apt |
| Persistence | Docker `--restart unless-stopped` | Windows Task Scheduler Logon trigger → `wsl.exe` |

**Time:** ~40 min (1 install + 1 alembic + 2 process starts + 1 Task Scheduler entry). Removed ~3GB of Docker images, eliminated Docker daemon dependency.

**Files changed:** Only `C:\Users\germi\OneDrive\Desktop\honcho\.env` (Docker hostnames → 127.0.0.1). Source code unchanged.

## Related Skills

- `hermes-profile-admin` — when you also need to add a WSL-managed service to a Hermes profile's mcp_servers
- `self-improving-agent` — for the write-back protocol after this kind of structural change
- `honcho` — Honcho-specific quirks (Honcho v3.x service names, env vars, deriver port)
