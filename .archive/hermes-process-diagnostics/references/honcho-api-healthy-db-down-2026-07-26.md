# Honcho API Healthy, Database Down (2026-07-26)

## Symptom

`honcho_context()` and `honcho_profile(peer="user")` both returned:
```json
{"error": "Honcho session could not be initialized."}
```

## Diagnostic Trace

### Step 1: Checked API health
```bash
curl -s http://127.0.0.1:8000/health
# → {"status":"ok"}
```
API appeared healthy. Prior skill version said this meant "API unreachable" was NOT the problem — but didn't cover the case where API IS reachable but DB is down.

### Step 2: Checked Docker containers
```bash
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Image}}"
```
Result:
```
NAMES              STATUS                        IMAGE
germi-deriver-1    Up 11 seconds                 honcho-deriver:latest
germi-api-1        Up 9 seconds                  honcho-api:latest
omniroute          Exited (0) 52 minutes ago     diegosouzapw/omniroute:latest
germi-redis-1      Exited (255) 16 minutes ago   redis:8.2
germi-database-1   Exited (255) 16 minutes ago   pgvector/pgvector:pg15
```

**Key finding:** `germi-api-1` and `germi-deriver-1` were Up (they auto-restart via `--restart unless-stopped`). But `germi-redis-1` and `germi-database-1` had Exited (255) — crashed during an unclean host state and did NOT auto-restart.

### Step 3: Fix
```bash
docker start germi-redis-1 germi-database-1 omniroute
# Wait 5s
curl -s http://127.0.0.1:8000/health
# → {"status":"ok"}  (was already OK, but now the DB is actually reachable)
```

### Step 4: Verify
Retried `honcho_context()` — succeeded, returned full session summary + peer card + observations.

## Root Cause

The Honcho API `/health` endpoint only checks whether the FastAPI process is alive. It does NOT perform a database connectivity check. When PostgreSQL or Redis is down, the API process starts normally and serves `/health` with `{"status":"ok"}`, but any tool call that requires a database query (session initialization, peer card retrieval, context loading) fails with "session could not be initialized."

The API and deriver containers had `--restart unless-stopped` policy, so they auto-restarted after the crash. The database and redis containers either had a different restart policy or crashed in a way that prevented auto-restart (exit code 255 = crash, not graceful stop).

## Lesson

**`{"status":"ok"}` from `/health` is necessary but not sufficient.** Always verify all 4 containers with `docker ps -a` when Honcho tools return hard errors. The API health endpoint is a process-level check, not a stack-level check.

## Patch Applied

Updated `hermes-process-diagnostics` skill:
- Step 3b: Added 3-row failure-mode table distinguishing API-down, DB-down-with-API-healthy, and configuration issues
- Step 4 decision tree: Added row for "API healthy but tools fail" → check database/redis containers
- Honcho Docker Stack Health Check: Added warning that `/health` doesn't check DB/Redis connectivity
