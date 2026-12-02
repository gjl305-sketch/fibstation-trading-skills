# CopilotKit Intelligence Docker — Troubleshooting Notes

## Container Roles

| Container | Image | Purpose | Expected State |
|-----------|-------|---------|----------------|
| provision-db | postgres:16-alpine | One-shot init: creates `intelligence_app` database | EXITED (0) = NORMAL |
| postgres | postgres:16-alpine | Persistent database | UP + healthy |
| redis | redis:7-alpine | Cache layer | UP + healthy |
| intelligence | ghcr.io/copilotkit/intelligence/composite:0.5.0 | App API + realtime gateway + thread-culler + migrations (s6-overlay) | UP + healthy |

## Key Findings (2026-06-14)

### provision-db Exiting (0) Is NORMAL
The `provision-db` container is a **one-shot init container**. It creates the `intelligence_app` database, then exits. Docker shows "Exited (0)" which means success. Do NOT restart it — it's done its job.

### Tables in `cpki` Schema, Not `public`
```bash
# WRONG — shows nothing:
docker exec <postgres> psql -U intelligence -d intelligence_app -c '\dt'

# RIGHT — check cpki schema:
docker exec <postgres> psql -U intelligence -d intelligence_app -c "SELECT tablename FROM pg_tables WHERE schemaname = 'cpki';"
```

14 tables: organizations, threads, agent_runs, run_state, projects, api_keys, etc.

### `docker compose restart` Does NOT Pick Up New .env Vars
**Pitfall:** `docker compose restart` only restarts containers with existing config. New environment variables from `.env` are NOT applied.

**Fix:** Use `--force-recreate`:
```bash
docker compose up -d --force-recreate <service_name>
```

### License Token Format
- **CopilotKit license**: JWT format (`eyJhbGciOi...`)
- **OpenAI API key**: `sk-proj-...` format
- These are DIFFERENT things. An OpenAI key cannot be used as a CopilotKit license token.
- `COPILOTKIT_LICENSE_TOKEN` goes in `.env`, referenced as `${COPILOTKIT_LICENSE_TOKEN:-}` in compose

### UnhandledPromiseRejection in Node.js
The intelligence container's Node.js app-api sometimes throws `ERR_UNHANDLED_REJECTION`. The s6-overlay auto-restarts the process. Service recovers automatically. Check logs with:
```bash
docker logs copilotkit-intelligence-intelligence-1 --tail 20 2>&1 | grep -i error
```

### Thread-Culler License Warning
```
licenseValid: false, licenseError: unknown_key
```
This means the `COPILOTKIT_LICENSE_TOKEN` is missing or invalid. Free tier works but limited to 200 threads, 72h retention.

## Compose File Environment Pass-Through
When adding new env vars to a compose file, they MUST be in the service's `environment:` block:
```yaml
intelligence:
  environment:
    DATABASE_URL: postgresql://...
    OPENAI_API_KEY: "${OPENAI_API_KEY:-}"   # Must reference .env var
```
Just adding to `.env` is NOT enough — the compose file must explicitly pass it.
