# MCP Process Proliferation — Root Cause Analysis

## The Bug

On Windows, every gateway restart (update, crash, Task Scheduler, Desktop Electron)
creates new MCP server subprocesses WITHOUT killing old ones. Within hours: 30-50
python.exe processes, each holding memory and ports.

## Root Cause

The framework's `_kill_orphaned_mcp_children()` (mcp_tool.py:5750) only tracks PIDs
in `_stdio_pids` — an **in-memory dict** local to each Python process.

When the gateway restarts:
1. Old process dies → its `_stdio_pids` dict is lost
2. New process starts → doesn't know about old MCP children
3. Old MCP children survive as invisible orphans

On Windows specifically:
- `os.getpgid` is unavailable (line 5817-5818) → no process-group cleanup
- Parent-death watchdog (line 2261-2271) is POSIX-only → no-op on Windows
- Result: orphaned MCP children survive indefinitely

## Why Desktop App Makes It Worse

The Hermes Desktop app (Electron) spawns its own `hermes_cli.main serve` process,
which spawns its own MCP servers. This is SEPARATE from the Task Scheduler gateway.
Result: two gateways × N MCP servers = 2N processes.

## The Fix (2 layers)

### Layer 1: Hermes_Gateway.cmd — Desktop App Guard
Phase 3 now checks for Hermes.exe (Desktop) before launching a second gateway.
If Desktop is running, Task Scheduler skips the launch.

### Layer 2: mcp_tool.py — Cross-Process Cleanup
`_kill_stale_mcp_processes_by_name()` scans ALL system processes via `tasklist`
for known MCP server image names and kills any not tracked by the current process.

Called from `discover_mcp_tools()` in a worker thread (non-blocking).
Runs before any new MCP servers are spawned.

Known MCP process names:
- alpaca-mcp-server
- moomoo-api-mcp
- mcp-tradier
- mcp-server-time
- copilotkit_mcp_bridge

## Critical Pitfall

**`hermes update` overwrites mcp_tool.py.** The fix is lost after every update.
Re-apply using the `mcp-proliferation-fix` skill instructions.

## How to Verify the Fix Is Applied

```bash
grep -c "_kill_stale_mcp_processes_by_name" hermes-agent/tools/mcp_tool.py
# Should return 2 (function definition + call site)
```

## How to Verify No Orphans Are Running

```bash
tasklist /FO CSV /NH | grep -i "mcp-server-time\|alpaca-mcp\|mcp-tradier\|moomoo-api-mcp\|copilotkit_mcp"
# Should return empty (no orphaned MCP servers)
```
