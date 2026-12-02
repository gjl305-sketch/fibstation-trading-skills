# Windows uv-Venv Python Dual Process Pattern

## Symptom
Process list shows 4+ `python.exe` processes running `-m hermes_cli.main serve` — 2 for each profile (one from venv Python, one from uv Python). The duplicates appear identical but use different executable paths.

## Root Cause
Hermes was installed via `uv`, which creates the venv as a lightweight reference to uv's managed Python:

```
# venv Python's base_prefix points to uv's Python, not the venv
sys.executable: .../venv/Scripts/python.exe
sys.base_prefix: %APPDATA%/uv/python/cpython-3.11.15-.../
```

The Hermes Desktop app's `resolveHermesBackend()` in `apps/desktop/electron/main.ts` has two resolution paths:
1. **`createActiveBackend()`** — uses `venv/Scripts/python.exe` explicitly (intended)
2. **`findOnPath('hermes')`** (fallback) — may resolve via system PATH, picking up uv's Python

Both resolve to the **same binary** at the filesystem level, just via different path entries. The process pool manager (`startPoolBackend`) re-spawns them automatically if killed.

## Detection
```bash
# List all Python gateway processes
wmic process where "name='python.exe'" get ProcessId,CommandLine

# Check if your venv is uv-managed
python -c "import sys; print('base_prefix:', sys.base_prefix)"
# If it shows %APPDATA%/uv/python/..., your venv is uv-managed
```

## Impact
- ✅ Cosmetic — inflates process list
- ✅ ~40-60MB extra RAM per duplicate pair
- ❌ Does NOT cause duplicate execution, order placement, or data corruption
- ❌ No trading impact

## Fix
**Accept as expected behavior** — the desktop app's pool manager re-spawns them. They are the same Python 3.11.15 binary.

For temporary cleanup during a session:
```powershell
# Kill uv-Python gateway duplicates (venv-only survivors)
Get-Process -Name python* | Where-Object { $_.Path -like '*uv*' -and $_.CommandLine -like '*hermes_cli*' } | Stop-Process -Force
```
Note: desktop app re-spawns within seconds.

## Verification
Healthy state: 2 Python processes (1 gateway + 1 slash_worker per active session). 4+ = duplicate pair(s).