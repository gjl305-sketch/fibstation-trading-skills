# OmniRoute Docker Deployment Pattern (Windows)

## When to Use
- npm install fails on native modules (ENOTEMPTY, peer dependency conflicts, engine mismatches)
- Need reliable, production-grade OmniRoute deployment on Windows
- Want auto-start on Windows login without Task Scheduler

## Why Docker Over npm on Windows
- Native module compilation fails frequently on Windows (better-sqlite3, @swc/core, framer-motion, lucide-react)
- npm peer dependency conflicts (react 18/19, marked 15/18)
- Node engine mismatch warnings (OmniRoute requires Node 22/24 LTS, Windows often has 25+)
- Docker image includes all pre-compiled native modules
- Docker handles auto-restart via `--restart unless-stopped`

## Deployment Steps

### 1. Start Docker Desktop (if not running)
```powershell
Start-Process 'C:\Program Files\Docker\Docker\Docker Desktop.exe' -WindowStyle Minimized
# Wait 15-30s for daemon
docker info --format '{{.ServerVersion}}'
```

### 2. Pull and Run OmniRoute
```bash
# Stop/remove any existing container
docker stop omniroute 2>/dev/null
docker rm omniroute 2>/dev/null

# Run with auto-restart and data persistence
docker run -d --name omniroute \
  --restart unless-stopped \
  --stop-timeout 40 \
  -p 20128:20128 \
  -e INITIAL_PASSWORD="Mi@mi1987" \
  -v "$USERPROFILE/.omniroute:/app/data" \
  diegosouzapw/omniroute:latest
```

### 3. Verify Health
```bash
# Wait for health check (30-60s)
docker ps --filter name=omniroute --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
docker inspect omniroute --format '{{.State.Health.Status}}'
curl -s http://localhost:20128/api/health
```

### 4. Auto-Startup Chain
```
Windows Login → Docker Desktop (registry Run key) → Docker daemon → OmniRoute container (unless-stopped)
```
**No Task Scheduler needed** — Docker Desktop starts via `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run` and restarts containers with `--restart unless-stopped`.

### 5. Configure Hermes Profiles
Update each profile's `config.yaml`:
```yaml
model:
  provider: openrouter
  base_url: 'http://localhost:20128/v1'
  default: auto
```

### 6. Restart Hermes Gateway
```bash
# From separate shell (not inside gateway process)
hermes gateway restart
```

## Key Configuration
| Setting | Value | Purpose |
|---------|-------|---------|
| Port | 20128 | Dashboard + API |
| Data volume | `~/.omniroute:/app/data` | Persists SQLite, .env, logs |
| Password | `INITIAL_PASSWORD` env | Sets dashboard auth |
| Restart policy | `unless-stopped` | Auto-restart on Docker daemon start |
| Health check | Built-in | Container health status |

## Dashboard Access
- URL: `http://localhost:20128`
- Default password: `CHANGEME` (overridden by `INITIAL_PASSWORD`)
- After login: Providers → connect free tiers (Kiro, Qoder, Pollinations, OpenCode Free) or paid (OpenRouter, DeepSeek, etc.)

## API Endpoint for Clients
```
Base URL: http://localhost:20128/v1
API Key: Copy from Dashboard → Endpoints
Model: auto (zero-config smart routing)
```

## Troubleshooting
| Issue | Fix |
|-------|-----|
| Container unhealthy | `docker logs omniroute` — check for port conflicts, DB corruption |
| Port 20128 in use | `netstat -ano | grep :20128` → kill PID |
| Auth fails | Verify `INITIAL_PASSWORD` env var was set on `docker run` |
| Dashboard won't load | Wait for health check to pass (can take 60s on first run) |
| Config not picked up | Restart Hermes gateway from OUTSIDE the gateway process |

## Related Skills
- `self-improving-agent` — bootstrap ritual includes Docker service verification
- `hermes-bootstrap-maintenance` — profile config updates, gateway restart patterns
- `honcho` — cross-profile config sync pattern

---

*Session: 2026-07-11 — npm install failed with ENOTEMPTY on framer-motion/lucide-react; Docker deployment succeeded in <5 min.*