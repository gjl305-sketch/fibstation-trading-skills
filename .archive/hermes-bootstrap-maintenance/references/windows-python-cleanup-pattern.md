# Windows Python Version Cleanup (uv-managed)

## Pattern (2026-07-13)

uv manages multiple Python versions under `C:\Users\<user>\AppData\Roaming\uv\python\`. Each version has:
- A full directory: `cpython-X.Y.Z-windows-x86_64-none/`
- A convenience symlink: `cpython-X.Y-windows-x86_64-none` → the full directory

### Which versions are used?

Map running processes to their Python binary:
```bash
wmic process where "ExecutablePath like '%cpython%'" get ProcessId,ExecutablePath,CommandLine /FORMAT:CSV
```

**Known consumers:**
| Python | Used By |
|--------|---------|
| cpython-3.11 (symlink → 3.11.15) | Hermes gateway, TUI workers, hermes venv base |
| cpython-3.14 (symlink → 3.14.4) | MCP servers (Alpaca, Moomoo, Tradier, Time) via uv tool/uvx |
| cpython-3.13 | Typically UNUSED — safe to delete |
| cpython-3.14.0 | Typically UNUSED when 3.14.4 exists — safe to delete |

### Safe deletion
```bash
# Check what's unused
wmic process where "ExecutablePath like '%cpython-3.13%'" get ProcessId 2>/dev/null
# If empty → safe to delete

# Delete unused versions
rm -rf ~/AppData/Roaming/uv/python/cpython-3.13.13-windows-x86_64-none/
rm -f ~/AppData/Roaming/uv/python/cpython-3.13-windows-x86_64-none  # symlink

rm -rf ~/AppData/Roaming/uv/python/cpython-3.14.0-windows-x86_64-none/
# Keep cpython-3.14.4 and its symlink (used by MCP servers)
```

### Broken shims in ~/.local/bin
After deleting a Python version, the shim in `~/.local/bin/` becomes broken:
```bash
# Check if shim points to deleted version
cat ~/.local/bin/python3.13.exe  # will be garbage if version deleted

# Remove broken shim
rm -f ~/.local/bin/python3.13.exe
```

### hermes venv structure
The hermes venv is built on cpython-3.11:
```
hermes-agent/venv/pyvenv.cfg → home = cpython-3.11-windows-x86_64-none
```
The venv's `python.exe` is in `venv/Scripts/python.exe`. Processes using this executable lock `.pyd` files, blocking `hermes update`.

## Docker CLI Plugin Cleanup

Large unused Docker CLI plugins can be removed from `C:\Program Files\Docker\cli-plugins\` (requires admin):

**Keep:** docker-compose.exe (32MB), docker-buildx.exe (65MB)
**Remove if unused:** docker-scout.exe (191MB), docker-agent.exe (98MB), docker-mcp.exe (45MB), docker-offload.exe (55MB), docker-ai.exe (18MB), docker-model.exe (28MB)

Total savings: ~432 MB

## .local/bin Audit

Check for duplicates and broken shims:
```bash
ls -la ~/.local/bin/
# Look for:
# - Identical files (same md5) → keep one
# - Broken shims (point to deleted Python versions) → remove
# - Unused tool binaries → ask user
```

Common duplicates found:
- `spawn` + `spawn.js` → identical (same md5), remove one
- `python3.X.exe` → shim to uv-managed Python, remove if version deleted
