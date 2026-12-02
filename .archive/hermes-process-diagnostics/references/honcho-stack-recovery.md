# Honcho 4-Container Stack Recovery

The Honcho self-hosted stack is 4 Docker containers that must run in the
correct order. They have inter-dependencies, and starting them in the wrong
order leaves the stack in a half-broken state.

## Container roles (verified 2026-07-21)

Container names use the project prefix (e.g. `germi-` from the
COMPOSE_PROJECT_NAME), not `honcho-`. Use `docker ps -a | grep germi` not
`docker ps -a | grep honcho`.

| Container | Image | Internal port | Binds on host? |
|-----------|-------|---------------|----------------|
| `germi-redis-1` | redis:8.2 | 6379 | No (internal only) |
| `germi-database-1` | pgvector/pgvector:pg15 | 5432 | No (internal only) |
| `germi-deriver-1` | honcho-deriver:latest | — (worker) | No |
| `germi-api-1` | honcho-api:latest | 8000 | **Yes — 127.0.0.1:8000** |

Only `germi-api-1` is exposed to the host on port 8000. The other three are
internal Docker services that the API and deriver talk to via Docker's
internal DNS.

## Recovery sequence (start in this order)

```bash
# Step 1: Redis (no deps)
docker start germi-redis-1 && sleep 2

# Step 2: Database (no deps, but takes longer to init)
docker start germi-database-1 && sleep 3

# Step 3: Deriver (depends on redis + database; runs the dream/observation cycles)
docker start germi-deriver-1 && sleep 3

# Step 4: API (depends on everything)
docker start germi-api-1
```

Total time: ~10 seconds for a clean start. If any container exits with
code 255 within seconds of starting, check its logs (next section).

## Health verification

```bash
# 1. API is up and healthy
curl http://127.0.0.1:8000/health
# Expected: {"status":"ok"}

# 2. All 4 containers are "Up" (not Exited)
docker ps -a --format '{{.Names}}|{{.Status}}' | grep germi
# Expected: 4 lines, all "Up X minutes"

# 3. Deriver is processing (not stuck on auth)
docker logs germi-deriver-1 --tail 20 | grep -E "Starting deriver|AuthenticationError"
# Expected: "Starting deriver queue processor" without AuthenticationError
```

## Diagnosing crashes

### Code 255 within seconds of `docker start`
Almost always one of:

1. **Missing LLM API key** on the deriver. The deriver has its own
   `DERIVER_MODEL_CONFIG__OVERRIDES__API_KEY` env var; copying it from
   the API service is not enough — it must be set explicitly on the
   deriver service in `docker-compose-honcho.yml`.

2. **PostgreSQL volume corruption** from an unclean shutdown (WSL crash,
   host reboot). Symptoms: deriver logs show
   `FATAL: the database system is starting up` and then dies.

3. **Stale postmaster.pid** inside the `germi_pgdata` Docker volume.
   This blocks the database from starting. Recovery:
   ```bash
   docker run --rm -v germi_pgdata:/data busybox rm -f /data/postmaster.pid
   docker start germi-database-1
   ```

### Code 137 (OOM kill)
The deriver ran out of memory. Increase the deriver service's memory limit
in `docker-compose-honcho.yml`:
```yaml
services:
  deriver:
    mem_limit: 2g
```

### Container keeps restarting every 30s
Loop of "Starting deriver" → "AuthenticationError" → exit 255 → restart.
Fix the LLM key as above. The deriver cannot recover on its own.

## Common gotchas

- **Container names change with COMPOSE_PROJECT_NAME.** If you change the
  project name in `.env`, the container names change too. Update cron jobs
  and scripts that reference the old names.

- **The API and deriver share the same image** (`honcho-api:latest` and
  `honcho-deriver:latest` are different images but both built from the
  same Dockerfile). The CMD differs. Don't accidentally start a deriver
  with the API's CMD, or vice versa.

- **`localhost:8000` is the right URL** for the API, NOT the container's
  internal port. The API service exposes 8000 on `0.0.0.0` and Docker
  binds it to the host's 127.0.0.1.

- **The peer card won't update for 8 hours** after a deriver restart. This
  is the dream cycle interval. Don't conclude that "the deriver is broken"
  just because `honcho_profile(peer="user")` returns an empty card right
  after a restart.

## When to give up on Honcho and switch to file-based memory

If after 3 restart attempts the deriver is still exit-255, or if
`honcho_conclude` continues to return HTTP 500, **stop trying to fix Honcho
this session.** Switch to file-based memory for all writes (SOUL.md,
context-notes.md, shared-notes.md, personal.md, MEMORY.md). The READ paths
are usually still healthy — you can still load `honcho_context` and
`honcho_profile` even when the deriver is down.

File-based memory is loaded on every session boot and survives across
sessions, so any facts you save there are durable.
