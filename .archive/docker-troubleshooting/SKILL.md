---
name: docker-troubleshooting
description: Docker and Docker Compose troubleshooting — diagnose and fix container startup failures, volume issues, compose file corruption, and post-migration recovery. ALSO covers Hermit toolchain pitfalls on Windows (no mingw builds exist).
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [docker, compose, troubleshooting, containers, devops, volumes, wsl, hermit]
---

# Docker & Docker Compose Troubleshooting

## CRITICAL: Hermit Has No Windows Builds

Hermit release assets on GitHub are ONLY darwin + linux — NO mingw/Windows builds. Running `curl -fsSL https://github.com/cashapp/hermit/releases/download/stable/install.sh | bash` on Windows will always fail with 404 because no `hermit-mingw*.gz` artifact exists. If a task requires Hermit on Windows:

1. **Option A:** Use WSL2 — run everything inside Linux native where Hermit works out of the box.
2. **Option B:** Skip Hermit — use system alternatives per project README (Rust 1.88+, Node 24+, pnpm 10+, just). Always check the upstream README for non-Hermit paths.
3. **Debug:** Before assuming a binary exists: `curl -s https://api.github.com/repos/<org>/<repo>/releases/latest | grep '"name"' | grep -i "mingw\|windows"`. Empty = no Windows build.

## When to Use

- Containers in restart loop or Exited state
- Docker Compose services missing or failing
- Volumes with stale/orphaned bind-mount paths (especially after WSL deletion)
- Compose files with placeholder or invalid environment values
- Post-environment-migration recovery (WSL → Windows, OS reinstall, host change)
- `docker-compose up` fails mysteriously

## Diagnostic Sequence

### 1. Check Container Status

```bash
docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

Look for: `Exited (255)`, `Restarting (1)`, `(unhealthy)`.

### 2. Read Exit Logs

```bash
docker logs --tail 50 <container_name>
```

Key patterns:
- `ValidationError: Input should be a valid boolean` → placeholder `***` values in env vars
- `No such file or directory` on volume mounts → orphaned bind-mount
- `address already in use` → port conflict
- Missing service errors → incomplete compose file

### 3. Validate Docker Compose File

```bash
docker compose -f "/path/to/docker-compose.yml" config
```

On Windows Git Bash, prefer `C:/Users/...` paths — MSYS `/c/Users/...` can resolve to invalid `C:\c\Users\...`. See `references/windows-compose-file-paths.md`.

This catches YAML errors, missing required fields, and invalid env var values before attempting to start containers.

### 4. Inspect Volume Mounts

```bash
docker volume ls
docker volume inspect <volume_name>
```

Look for volumes with source paths referencing deleted environments (e.g., `/run/desktop/mnt/host/wsl/...` after WSL deletion).

## Common Fixes

### A. Crash-Loop from Invalid Environment Values

**Symptom:** Container logs show Pydantic ValidationError or similar parsing errors for env vars.

**Cause:** Placeholder or redacted values like `***` used as literal env var values.

**Fix:**
1. Identify the real values (check with user, password manager, or service dashboard)
2. Update the compose file with correct values
3. Recreate containers: `docker-compose up -d --force-recreate`

**Reliable file writing** (shell heredocs silently truncate with special characters):
```python
# Use Python to write compose files with special characters (API keys, etc.)
python3 -c "
content = '''services:
  myservice:
    environment:
      - MY_API_KEY=sk-or-v1-...
'''
with open(r'C:\path\to\docker-compose.yml', 'w', encoding='utf-8') as f:
    f.write(content)
print('Written successfully')
"
```

### B. Orphaned WSL Volume Bind-Mounts

**Symptom:** `failed to mount local volume: mount /run/desktop/mnt/host/wsl/...: no such file or directory`

**Fix:**
```bash
# 1. Stop and remove containers
docker-compose -f /path/to/compose.yml down

# 2. Remove the orphaned volume (may need to force)
docker stop $(docker ps -aq)  # stop all if needed
docker volume rm <volume_name>

# 3. Recreate volume (will be created fresh on next up)
# If volume is 'external: true' in compose, create it manually:
docker volume create <volume_name>

# 4. Start fresh
docker-compose -f /path/to/compose.yml up -d
```

**In the compose file**, change orphaned volumes from external to internal:
```yaml
# Before (broken):
volumes:
  my_volume:
    external: true

# After (self-managed):
volumes:
  my_volume:
```

### C. Missing Services in Compose File

**Symptom:** Service containers don't exist even though the compose file should define them.

**Cause:** File corruption, truncation during migration, or incomplete edits.

**Diagnosis:**
```bash
# Check what services are actually defined
docker-compose config --services
# vs what should be running
docker images | grep <project>
```

**Fix:** Reconstruct the missing service blocks. Check Docker images for the expected service names:
```bash
docker images --format "{{.Repository}}" | sort -u
```

Each image tag often corresponds to a service (e.g., `honcho-api`, `honcho-deriver`).

### D. Compose YAML corruption from incremental patches

**Symptom:** `docker compose config` fails or list items appear under the wrong key (e.g. `- /app/node_modules` nested under `depends_on`, duplicate `depends_on` blocks).

**Cause:** Fuzzy `patch` on `docker-compose.yml` can mis-indent YAML.

**Fix:** Read the full file; rewrite cleanly with `write_file`. Validate:

```bash
docker compose -f "C:/Users/germi/path/docker-compose.yml" config --services
```

**Hermes + Fib:** Mount `%LOCALAPPDATA%/hermes` at `/hermes-data:ro` and set `HERMES_ROOT=/hermes-data` on app and bridge services so OpenRouter loads from Hermes `.env` without duplicating keys in compose. See `self-improving-agent` → `references/fib-station-openrouter-hermes-wiring.md`.

### E. Cross-Platform Native Binary Mismatch (Node/npm)

**Symptom:** `Error: You installed esbuild for another platform than the one you're currently using` (often when copying `node_modules` from Windows host to Linux container).

**Cause:** Native binaries (esbuild, etc.) are architecture-specific.

**Fix:**
1. Add `node_modules` to `.dockerignore` to prevent copying host binaries.
2. Ensure Docker Compose uses anonymous volumes for dependencies:
   ```yaml
   volumes:
     - ./:/app
     - /app/node_modules  # Linux container will populate this fresh
   ```
3. Rebuild with `--force-recreate` to trigger clean `npm install`.

## Recovery After WSL Migration

When WSL distros are deleted, Docker resources referencing WSL paths break:

1. **Volumes** — External volumes with WSL bind-mount sources become orphaned. Remove and recreate.
2. **Container configs** — Existing containers reference stale paths. Remove all containers and recreate.
3. **Compose files** — May have been partially corrupted during migration. Validate and rewrite using Python (not heredoc).
4. **Networks** — Usually survive but may need recreation: `docker network create <network_name>`.

### F. Docker Desktop WSL Proxy Loop (Cmd Windows Popping Up Every Few Seconds)

**Symptom:** Visible `cmd.exe` windows open every 5 seconds with errors like:
```
DockerDesktop/Wsl/ExecError: wsl.exe -d ubuntu -u root -e /run/docker-desktop/docker-desktop-user-distro proxy
WSL ERROR: CreateProcessCommon:809: execvpe failed: Exec format error
```

**Cause:** A WSL distro is stuck in "Uninstalling" state (or corrupted). Docker Desktop retries connecting to it in a loop, spawning visible cmd windows each time.

**Diagnosis:**
```bash
# Check WSL distro states
wsl --list --verbose
# Look for distros with state "Uninstalling" or unusual states
```

**Fix:**
```bash
# 1. Shutdown WSL completely (stops the retry loop)
wsl --shutdown

# 2. Unregister the stuck distro
wsl --unregister <stuck-distro-name>

# 3. Verify clean state (should only show Running/Stopped)
wsl --list --verbose

# 4. Restart Docker Desktop if cmd windows persist
```

**If `wsl --unregister` fails with "Access is denied":**
- Stop Docker Desktop first (system tray → Quit Docker Desktop)
- Then run `wsl --shutdown` and `wsl --unregister`
- Restart Docker Desktop after

**Prevention:** When uninstalling a WSL distro via Docker Desktop UI, verify it completes. If it gets stuck, use `wsl --unregister` from the command line instead.

See `references/windows-docker-desktop-wsl-issues.md` for the full diagnostic playbook.

### C. cmake Not Installed (Windows pip Fallback)

**Symptom:** Rust crate compilation fails with `"failed to execute command: program not found - is cmake not installed?"`

**Cause:** Native C++ crate (e.g. `audiopus_sys`, `ort-sys`) needs cmake to compile. Chocolatey may fail with "Access denied" on Windows.

**Fix — pip install cmake:**
```bash
pip install cmake
# cmake 4.4.2 installed successfully at ~/AppData/Local/hermes/hermes-agent/venv/Scripts/cmake
```

**Verification:** `cmake --version` returns version number.

**Why this works:** The `cmake` pip package bundles a statically-linked cmake binary — no admin required, no system PATH modification needed. The binary lands in the active Python venv's `Scripts/` directory and is available on PATH when the venv is active.

### D. SQLite-Backed Container Config Reverts on Restart

**Symptom:** You update a config value in a container's SQLite database (e.g., OmniRoute's `storage.sqlite`), but after `docker restart`, the change is gone.

**Cause:** Many containers (OmniRoute, etc.) cache their SQLite config in memory at startup and write it back on shutdown. A `docker restart` triggers the shutdown-write (reverting your change) then loads the reverted config on start.

**Fix — Stop-Update-Start pattern:**
```bash
# 1. STOP the container (no shutdown-write while stopped)
docker stop <container>

# 2. Update SQLite while container is stopped
python3 -c "
import sqlite3, json
conn = sqlite3.connect('/path/to/storage.sqlite')
c = conn.cursor()
c.execute('SELECT value FROM key_value WHERE key = \"config\"')
config = json.loads(c.fetchone()[0])
config['whitelist'] = ['127.0.0.1', '::1']  # example fix
c.execute('UPDATE key_value SET value = ? WHERE key = \"config\"', (json.dumps(config),))
conn.commit()
conn.close()
print('Updated')
"

# 3. START the container (reads fresh SQLite)
docker start <container>
```

**Key rule:** `docker restart` = stop + start in quick succession. The stop-phase write-back overwrites your change before start-phase can read it. Always use explicit `docker stop` → edit → `docker start` when modifying SQLite configs of running containers.

**Verification:**
```bash
# After start, verify the config was loaded
curl -s http://localhost:PORT/endpoint | head -20
```

## Honcho Containers: Free-Model Only (Standing User Rule)

Honcho LLM containers (germi-api-1, germi-deriver-1) must use OpenRouter
FREE/cheapest models ONLY — never gpt-* or any paid OpenAI chat model.
Pin EVERY LLM path or honcho silently falls back to `openai/gpt-4o-mini` on
its own key (billable, unwanted):

- `DERIVER_MODEL_CONFIG__OVERRIDES__MODEL`
- `LLM_OPENAI_MODEL` (api AND deriver containers)
- `DIALECTIC_LEVELS__{minimal,low,medium,high,max}__MODEL_CONFIG__OVERRIDES__MODEL`
  — a dialectic level with only API_KEY/BASE_URL set still defaults to gpt-4o-mini.
  The `...__MODEL` override is mandatory on EVERY level.

Verification before recreating: `docker inspect` env grep must show zero
`gpt-`/`openai/` chat models; the chosen model must return HTTP 200 on
OpenRouter with the container key. After recreate: `/health` 200,
conclusion write HTTP 201, and `honcho_reasoning` answers via the free model.

Verified free models: `inclusionai/ling-3.0-flash-fin:free` ($0/$0, preferred),
`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (fallback). Embedding
stays `openai/text-embedding-3-small` — it is an embedding, not a chat model.
Full env-file recipe: `references/honcho-docker-recovery.md`.

## Post-Fix Verification

```bash
# All containers healthy
docker ps --format "table {{.Names}}\t{{.Status}}"

# API responding (adjust path)
curl -s http://localhost:8000/health

# No restart loops — wait 30s, re-check status
sleep 30 && docker ps --format "table {{.Names}}\t{{.Status}}"
```

### Removing Unused Containers (Fib-Station Specific)

When working with Fib-Station containers, you may accumulate stopped containers that need cleanup. See `references/fib-station-container-cleanup.md` for detailed procedures.
