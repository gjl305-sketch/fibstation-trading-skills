# Windows Docker Desktop + WSL Issues

## WSL Proxy Loop (2026-07-13)

### Root Cause
Docker Desktop uses WSL2 as its backend. It runs a proxy process inside the WSL distro (`/run/docker-desktop/docker-desktop-user-distro`). When a distro gets stuck in "Uninstalling" state (via Docker Desktop UI), Docker keeps retrying to connect → spawns visible cmd windows every few seconds.

### Error Message
```
DockerDesktop/Wsl/ExecError: c:\windows\system32\wsl.exe -d ubuntu -u root -e /run/docker-desktop/docker-desktop-user-distro proxy --distro-name ubuntu
WSL (588 - Relay) ERROR: CreateProcessCommon:809: execvpe(/run/docker-desktop/docker-desktop-user-distro) failed: Exec format error
```

### Diagnostic Steps
1. `wsl --list --verbose` — check for "Uninstalling" state
2. `tasklist /FI "IMAGENAME eq cmd.exe"` — count cmd windows
3. `wmic process where "CommandLine like '%wsl%'" get ProcessId,CommandLine` — find WSL processes

### Fix Sequence
```bash
wsl --shutdown                    # Stop all WSL instances
wsl --unregister <stuck-distro>   # Remove the stuck distro
wsl --list --verbose              # Verify clean state
# Restart Docker Desktop if needed
```

### Related: Docker CLI Plugin Bloat
Docker installs many CLI plugins in `C:\Program Files\Docker\cli-plugins\`. Some are large and unused:

| Plugin | Size | Needed? |
|--------|------|---------|
| docker-compose.exe | 32 MB | ✅ Yes (containers) |
| docker-buildx.exe | 65 MB | ✅ Yes (building) |
| docker-scout.exe | 191 MB | ❌ Only if using `docker scout` |
| docker-agent.exe | 98 MB | ❌ Only if using `docker agent` |
| docker-mcp.exe | 45 MB | ❌ Only if using Docker MCP |
| docker-offload.exe | 55 MB | ❌ Only if using cloud build offload |
| docker-ai.exe | 18 MB | ❌ Only if using Docker AI |
| docker-model.exe | 28 MB | ❌ Only if using Docker Model Runner |

**To remove** (requires admin): Delete from `C:\Program Files\Docker\cli-plugins\` via elevated PowerShell.

---

## WSL Distro Management

### List all distros with state
```bash
wsl --list --verbose
# Output: NAME  STATE  VERSION
# * Ubuntu  Stopped  2
#   docker-desktop  Running  2
```

### Common states
- **Running** — actively using resources
- **Stopped** — idle, safe
- **Uninstalling** — STUCK if it persists >30 seconds → needs `wsl --unregister`

### Force stop all WSL
```bash
wsl --shutdown
# This kills all WSL instances immediately
```

### Remove a distro
```bash
wsl --unregister <name>
# Destroys the distro and all its data
```
