# OmniRoute Docker Deployment on Windows (Session 2026-07-11)

## Context
- npm install of `omniroute` failed repeatedly on Windows due to native module compilation errors (ENOTEMPTY, peer dependency conflicts, Node engine mismatch).
- User has existing OmniRoute data at `~/.omniroute` (SQLite DB, WAL/SHM, .env with encryption key, logs, backups).
- Need: reliable production deployment, auto-start on Windows login, preserved data.

## Solution: Docker Deployment

### Why Docker Over npm on Windows
| Issue | npm on Windows | Docker |
|-------|----------------|--------|
| Native modules | `framer-motion`, `lucide-react`, `@swc/core`, `better-sqlite3` fail to compile | Pre-compiled in image |
| Peer dependencies | React 18/19 conflicts, marked 15/18 conflicts | Resolved in image |
| Node engine | OmniRoute requires 22/24 LTS; Windows often has 25+ | Image pinned to correct Node |
| Auto-restart | Requires Task Scheduler + wrapper script | `--restart unless-stopped` |
| Process isolation | Shares host env, PATH conflicts | Isolated container |

### Deployment Commands
```bash
# 1. Ensure Docker Desktop running
Start-Process 'C:\Program Files\Docker\Docker\Docker Desktop.exe' -WindowStyle Minimized
# Wait 15-30s, then:
docker info --format '{{.ServerVersion}}'

# 2. Pull and run with data mount + password
docker stop omniroute 2>/dev/null
docker rm omniroute 2>/dev/null
docker run -d --name omniroute \
  --restart unless-stopped \
  --stop-timeout 40 \
  -p 20128:20128 \
  -e INITIAL_PASSWORD="Mi@mi1987" \
  -v "$USERPROFILE/.omniroute:/app/data" \
  diegosouzapw/omniroute:latest

# 3. Verify
docker ps --filter name=omniroute --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
docker inspect omniroute --format '{{.State.Health.Status}}'
curl -s http://localhost:20128/api/health

# 4. Login test
curl -s -X POST http://localhost:20128/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"password":"Mi@mi1987"}'
# Expected: {"success":true}
```

### Auto-Startup Chain (No Task Scheduler Needed)
```
Windows Login
  → Docker Desktop (registry Run key: HKCU\Software\Microsoft\Windows\CurrentVersion\Run)
    → Docker daemon starts
      → Container `omniroute` (restart policy `unless-stopped`)
        → OmniRoute API on 20128
```

### Data Persistence
- Mount: `~/.omniroute` → `/app/data`
- Preserves: `storage.sqlite`, `.env` (encryption key), `logs/`, `db_backups/`, `recovery-*/`
- Password: `INITIAL_PASSWORD` env var sets dashboard auth on first run; after that, password hash stored in DB `settings.password`

### Hermes Profile Integration
OmniRoute added as **custom provider in model_catalog** (not base_url override):

```yaml
# In each profile's config.yaml
model:
  provider: openrouter
  base_url: ''  # or https://openrouter.ai/api/v1
  default: openai/gpt-4.1-mini  # primary provider unchanged

model_catalog:
  enabled: true
  providers:
    omniroute:
      name: "OmniRoute (Local)"
      base_url: "http://localhost:20128/v1"
      api_key_env: "OMNIROUTE_API_KEY"
      models:
        - "auto"
        - "auto/coding"
        - "auto/fast"
        - "auto/cheap"
        - "auto/offline"
        - "auto/smart"
      description: "OmniRoute local gateway — 237 providers, RTK+Caveman compression, auto-fallback"
  ttl_hours: 24
  url: https://hermes-agent.nousresearch.com/docs/api/model-catalog.json
```

- `OMNIROUTE_API_KEY` in `~/.hermes/.env` (or profile `.env`)
- In provider picker, select **`OmniRoute (Local)`** → uses local gateway
- Primary provider (OpenRouter) unchanged for normal operations

### Password Management
- **INITIAL_PASSWORD** env var only works on **first run** (empty DB)
- To change password after first run:
  1. Update DB directly: `UPDATE key_value SET value='"$2b$12$<bcrypt-hash>"' WHERE namespace='settings' AND key='password';`
  2. Or use dashboard → Settings → Change Password (if available)
  3. Regenerate bcrypt hash: `python -c "import bcrypt; print(bcrypt.hashpw(b'Mi@mi1987', bcrypt.gensalt(12)).decode())"`

### Troubleshooting
| Symptom | Fix |
|---------|-----|
| **OmniRoute causes system-wide timeouts** | OmniRoute Docker container (port 20128) running Next.js dev server can cause ALL local operations to timeout — curl, filesystem reads, simple `ls` hang for 15s+. Happens even when config does NOT use OmniRoute as active provider. **Detection**: 3+ consecutive tool timeouts across different tools. **Fix**: `docker stop omniroute`, verify port 20128 shows only TIME_WAIT. OmniRoute's Next.js dev server + Docker networking overhead = resource contention on Windows. Config does NOT need OmniRoute to be running. **Pattern**: when multiple tool calls timeout with no common dependency, check Docker container resource usage first (`docker stats --no-stream`). |
| Container unhealthy | `docker logs omniroute` — check port 20128 conflict, DB corruption |
| Auth fails | Verify `INITIAL_PASSWORD` was set on `docker run`; check DB password hash |
| Dashboard 404 | Wait for health check (60s first run); check `docker ps` status |
| Config not picked up | Restart Hermes gateway **from outside** (`hermes gateway restart` in fresh terminal) |
| Data not persisted | Verify mount: `docker inspect omniroute | grep -A5 Mounts` |

### Related
- `references/headroom-cleanup-pattern.md` — cleanup pattern for removed proxies
- `references/cross-profile-cron-architecture.md` — multi-profile config management
- `self-improving-agent` skill → bootstrap ritual includes Docker service verification