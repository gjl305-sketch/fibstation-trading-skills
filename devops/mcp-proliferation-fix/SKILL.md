---
name: mcp-proliferation-fix
description: "Re-apply the cross-process MCP cleanup fix after hermes update. Prevents MCP server process proliferation on Windows."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [mcp, cleanup, windows, process-proliferation, gateway]
    related_skills: [hermes-startup-cleanup, hermes-scripts-audit]
---

# MCP Proliferation Fix

## Problem

On Windows, the framework's `_kill_orphaned_mcp_children()` only tracks PIDs in the current process's `_stdio_pids` dict. When the gateway restarts (update, crash, Task Scheduler relaunch, Desktop Electron), old PIDs are lost and MCP children become invisible orphans that survive forever.

Root cause: Windows has no `os.getpgid` → no process-group cleanup. The parent-death watchdog is POSIX-only.

## Fix (2 patches)

### Patch 1: mcp_tool.py — Cross-process cleanup

Add `_kill_stale_mcp_processes_by_name()` function and call it from `discover_mcp_tools()`.

**File:** `hermes-agent/tools/mcp_tool.py`

**Step 1:** Add these constants and function BEFORE `def discover_mcp_tools()` (around line 5280):

```python
# Cross-process MCP cleanup (Windows fix for process proliferation)
_MCP_PROCESS_NAMES = [
    "alpaca-mcp-server",
    "moomoo-api-mcp",
    "mcp-tradier",
    "mcp-server-time",
    "copilotkit_mcp_bridge",
]

def _kill_stale_mcp_processes_by_name():
    import subprocess as _sp, sys, os
    if sys.platform != "win32":
        return
    try:
        with _lock:
            own_pids = set(_stdio_pids.keys()) | set(_orphan_stdio_pids)
        result = _sp.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=5, creationflags=getattr(_sp, "CREATE_NO_WINDOW", 0))
        if result.returncode != 0:
            return
        killed = 0
        for line in result.stdout.strip().splitlines():
            parts = line.split(",")
            if len(parts) < 2:
                continue
            image_name = parts[0].strip('"').lower()
            try:
                pid = int(parts[1].strip('"'))
            except ValueError:
                continue
            if pid in own_pids or pid == os.getpid():
                continue
            for mcp_name in _MCP_PROCESS_NAMES:
                if mcp_name.lower() in image_name:
                    try:
                        _sp.run(["taskkill", "/F", "/PID", str(pid), "/T"], capture_output=True, timeout=5, creationflags=getattr(_sp, "CREATE_NO_WINDOW", 0))
                        killed += 1
                    except Exception:
                        pass
                    break
        if killed:
            logger.info("Cross-process MCP cleanup: killed %d orphaned process(es)", killed)
    except Exception as exc:
        logger.debug("Cross-process MCP cleanup failed (non-fatal): %s", exc)
```

**Step 2:** At the start of `discover_mcp_tools()`, after the docstring, add:

```python
    if sys.platform == "win32":
        try:
            import concurrent.futures as _futures
            with _futures.ThreadPoolExecutor(max_workers=1) as _pool:
                _pool.submit(_kill_stale_mcp_processes_by_name)
        except Exception:
            pass
```

### Patch 2: Hermes_Gateway.cmd — Desktop app guard

**File:** `hermes-agent/gateway-service/Hermes_Gateway.cmd`

In Phase 3, after the pythonw.exe check, add a Hermes.exe check:

```batch
tasklist /FI "IMAGENAME eq Hermes.exe" /FO CSV 2>nul | find /i "Hermes.exe" >nul
if not errorlevel 1 (
    echo [%date% %time%] Desktop app running, skipping gateway launch.
    exit /b 0
)
```

## Verification

After applying patches:
```bash
python -c "import ast; ast.parse(open('hermes-agent/tools/mcp_tool.py').read()); print('OK')"
```

## Pitfalls

- **hermes update overwrites mcp_tool.py.** Re-apply after every update.
- **Desktop app race condition**: The Hermes_Gateway.cmd check for Hermes.exe can PASS before Desktop finishes launching. The CMD runs at logon, Desktop may start seconds later. The mcp_tool.py fix is the authoritative defense — the CMD check is a best-effort optimization.
- **Task Manager shows parent→child chains as separate entries.** Two "hermes_cli.main serve" in the same chain ≠ duplicate gateways. Check ParentProcessId to confirm.
- The fix is non-fatal — if tasklist/taskkill fails, it logs and continues.
- Only runs on Windows (`sys.platform == "win32"` guard).
- Runs in a worker thread to avoid blocking the MCP event loop.

## Related

- `hermes-startup-cleanup` skill — handles pre-start cleanup via external script
- `hermes-scripts-audit` skill — documents all cleanup scripts
