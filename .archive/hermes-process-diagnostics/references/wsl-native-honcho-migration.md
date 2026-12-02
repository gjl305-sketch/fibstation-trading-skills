# WSL Native Honcho Migration — Recipe

Captured 2026-07-21 20:30 CT. Worked end-to-end. Use this recipe when migrating
Honcho (or any Linux-only Python service) from Docker to WSL2 native.

## When to use

- Honcho is down because `com.docker.service` stopped (and it will keep stopping
  if `StartType=Manual`)
- User says "windows containers" or "i have wsl" or "get rid of docker"
- Honcho upstream is Linux-only (it is — Python 3.13-slim-bookworm base)
- You have WSL2 enabled with a default Ubuntu distro

## What this replaces

Removes these Docker artifacts:
- `germi-api-1` (Honcho API on :8000)
- `germi-deriver-1` (Honcho deriver worker)
- `germi-redis-1` (Redis on :6379)
- `germi-database-1` (Postgres+pgvector on :5432)

Replaces with: native WSL Ubuntu processes (no Docker, no containers, no daemon).

## Recipe

### 1. Verify WSL2

```bash
wsl --status
wsl -l -v
```

Expect: Ubuntu distro (NOT `Ubuntu-24.04` — the default WSL distro is named just `Ubuntu`), version 2. Start it if stopped:
`wsl -d Ubuntu -e bash -c "echo alive"`.

**WSL output encoding note:** `wsl -l -v` output on this host comes back as UTF-16LE with null bytes between characters. Pipe through `iconv -f UTF-16LE -t UTF-8` or `tr -d '\0' | tr -d '\r'` to read it in MSYS bash.

### 2. Install system services in WSL

```bash
wsl -d Ubuntu -e bash -c "sudo apt-get update -qq && \
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
    postgresql postgresql-contrib postgresql-16-pgvector \
    redis-server git build-essential"
```

If `postgresql-16-pgvector` 404s: check `apt-cache search postgresql-1?-pgvector`
and substitute the matching Postgres major version.

### 3. Install uv

```bash
wsl -d Ubuntu -e bash -c "curl -LsSf https://astral.sh/uv/install.sh | sh"
# uv installs to ~/.local/bin — prepend to PATH for every subsequent call
# export PATH=\$HOME/.local/bin:\$PATH
```

### 4. Create Honcho DB and user

```bash
wsl -d Ubuntu -e bash -c "sudo -u postgres psql -c \"CREATE USER honcho WITH PASSWORD 'honcho' SUPERUSER;\" && \
  sudo -u postgres psql -c \"CREATE DATABASE honcho OWNER honcho;\" && \
  sudo -u postgres psql -d honcho -c \"CREATE EXTENSION IF NOT EXISTS vector;\""
```

### 5. Start services

```bash
wsl -d Ubuntu -e bash -c "sudo service postgresql start && \
  sudo service redis-server start && sleep 2 && \
  redis-cli ping && \
  sudo -u postgres psql -d honcho -c 'SELECT extversion FROM pg_extension WHERE extname = $$vector$$;'"
```

Both must respond: `PONG` for Redis, `0.6.0` for pgvector.

### 6. Clone Honcho source

```bash
wsl -d Ubuntu -e bash -c "cd /mnt/c/Users/germi/OneDrive/Desktop && \
  git clone https://github.com/plastic-labs/honcho.git"
```

Lives on Windows filesystem so edits + data persist across WSL reboots.
Source on `/mnt/c/...` is ~30% slower than `/home/...` in benchmarks but for
Honcho (10-100 RPS) the difference is invisible. Stick with `/mnt/c/...` for
"all Hermes files in one place" consistency.

### 7. Write .env (point at 127.0.0.1, NOT 0.0.0.0, NOT `database`/`redis` hostnames)

Edit `C:/Users/germi/OneDrive/Desktop/honcho/.env`:

```env
DB_CONNECTION_URI=postgresql+psycopg://honcho:honcho@127.0.0.1:5432/honcho
AUTH_USE_AUTH=false
CACHE_ENABLED=true
CACHE_URL=redis://127.0.0.1:6379/0?suppress=true
# ... plus all LLM provider config from prior .env
```

Critical: `127.0.0.1` not `0.0.0.0` (security) and not `database`/`redis`
(those were Docker compose service names — they don't resolve in WSL).

### 8. Install dependencies + run migrations + start

```bash
wsl -d Ubuntu -e bash -c "export PATH=\$HOME/.local/bin:\$PATH && \
  cd /mnt/c/Users/germi/OneDrive/Desktop/honcho && \
  uv sync && \
  uv run alembic upgrade head && \
  uv run fastapi dev src/main.py & \
  uv run python -m src.deriver & \
  wait"
```

`uv sync` takes 2-5 min (heavy stack: turbopuffer, lancedb, pyarrow,
scikit-learn, pgvector, fastapi, sqlalchemy, redis). Run as background
process; the `&` backgrounding and `wait` pattern keeps the WSL shell alive
for both child processes.

### 9. Verify from Windows

```bash
curl http://127.0.0.1:8000/health
# expect: {"status":"ok"}
```

If this returns connection refused, WSL localhostForwarding is off. Fix:

```bash
# Edit C:\Users\germi\.wslconfig
[wsl2]
localhostForwarding=true
```

Then `wsl --shutdown` from PowerShell and start the WSL services again.

### 10. Verify Honcho tools from Hermes

From any Hermes session:

```python
honcho_profile(peer="user")     # should return facts
honcho_context()                  # should return session summary
```

**Diagnostic signal:** If `honcho_profile` returns "session could not be initialized" (not an auth error, not a 404), the Honcho API at port 8000 is unreachable. Check `curl http://127.0.0.1:8000/health` from Windows first — if that fails, the API process isn't running in WSL. This is NOT a schema or peer-ID issue — it's a connectivity issue. See `hermes-process-diagnostics` §Step 3b for the full diagnostic sequence.

If both work, the migration is complete. Stop the 4 Docker containers and
remove their images:

```bash
docker rm germi-api-1 germi-deriver-1 germi-redis-1 germi-database-1
docker rmi honcho-api:latest honcho-deriver:latest redis:7-alpine postgres:16-alpine
```

Reclaim ~3GB of disk. Docker stays for OmniRoute (different stack).

## Caveats

- **WSL cold start**: 2-3s after `wsl -d Ubuntu -e bash -c "..."` first call
  on any reboot. Add a 5s sleep in the boot cascade if running from Task
  Scheduler.
- **Postgres + Redis auto-start**: WSL services are NOT auto-started at
  WSL boot. You need a boot script (`/etc/rc.local` or systemd unit) to
  `service postgresql start` and `service redis-server start` on every WSL
  boot. Otherwise the next reboot breaks Honcho silently.
- **uv reinstall on WSL factory reset**: if user runs `wsl --unregister Ubuntu`,
  uv, honcho source, .env all gone. The Docker stack would still survive.
  Trade-off: WSL is faster day-to-day, Docker is more durable.
- **No port forwarding if WSL distro restarts mid-session**: `wsl --shutdown`
  drops all WSL sockets. Honcho will be unreachable until services restart.
  Mitigation: Task Scheduler auto-restart on logon covers cold boot, but
  not mid-session WSL crashes.
- **Hugging Face / OpenAI / etc API keys**: stored in `.env` which lives on
  the Windows filesystem (`/mnt/c/Users/germi/...`). Back up the Honcho dir
  with the rest of Hermes state.

## Verification checklist

- [ ] `curl http://127.0.0.1:8000/health` returns 200 from Windows
- [ ] `honcho_profile(peer="user")` returns data from Hermes
- [ ] `honcho_context()` returns session summary
- [ ] `docker ps --filter name=germi` returns empty (all 4 stopped + removed)
- [ ] `wsl -d Ubuntu -e bash -c "ss -tlnp | grep 8000"` shows python3 listening
- [ ] `wsl -d Ubuntu -e bash -c "ss -tlnp | grep 5432"` shows postgres listening
- [ ] `wsl -d Ubuntu -e bash -c "ss -tlnp | grep 6379"` shows redis-server listening
- [ ] Reboot test: `wsl --shutdown` then `wsl -d Ubuntu -e bash -c "sudo service
      postgresql start && sudo service redis-server start"` and re-verify

## Why this beats Docker for this user

| Concern | Docker (4 containers) | WSL2 native |
|---|---|---|
| `com.docker.service` death recurring outage | Yes (every clean reboot) | No (service not involved) |
| Image cache disk usage | ~3GB | 0 |
| Cold start time | ~30s (daemon + 4 containers) | ~3s (no daemon) |
| Port bridge surprises | Possible (WSL2 VM) | Direct localhost |
| Native systemd | No | Yes |
| Direct source edits from VS Code | Through Docker volumes | Native, on Windows FS |
| Service restart on crash | Docker auto-restart policy | None — must add systemd unit or supervisor |

The cost: no auto-restart on crash. Mitigation: write a systemd unit for
postgres + redis (or supervisord, or a WSL `boot.sh` that runs both as
background processes). Without this, a WSL reboot breaks Honcho until
manual `service postgresql start && service redis-server start` runs.
