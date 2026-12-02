---
name: hermes-startup-cleanup
description: >-
  Pre-start process cleanup and staggered service launcher for Hermes Agent
  profiles. Kills stale MCP servers, gateways, and orphaned processes by port,
  process name, or window title before starting fresh instances. Prevents port
  conflicts and resource fights across profiles.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [startup, cleanup, process-management, task-scheduler, mcp, cron]
    category: devops
when_to_use:
  - Hermes gateway or MCP servers fail to start due to port conflicts
  - Multiple gateway/MCP instances are fighting for the same port
  - Task Scheduler launches overlap with manual restarts
  - Cron jobs across profiles fire simultaneously and cause resource contention
  - After system crash or reboot, stale processes block new launches
when_not_to_use:
  - Single-profile setups with no MCP servers
  - Linux/macOS (this is Windows-specific with taskkill/netstat/tasklist)
---

# Hermes Startup & Cleanup System

## Architecture
- **Single gateway** serves all 5 profiles (default, hermes-trading, moomoo, tradier, cron)
- **Cron profile** hosts all cron jobs and MCP servers
- **Task Scheduler** runs `Hermes_Gateway.cmd` on login, which calls cleanup before gateway launch
- **Staggered cron jobs** with 3-minute gaps prevent simultaneous resource fights

## Files

| File | Purpose |
|------|---------|
| `scripts/hermes_cleanup.py` | Process killer engine — kill by port, name, title |
| `scripts/hermes_startup.py` | Staggered launcher with cleanup-before-start |
| `scripts/hermes_clean_start.py` | Single entry point for clean startup |
| `scripts/hermes-gateway-launcher.py` | Task Scheduler entry point |
| `gateway-service/Hermes_Gateway.cmd` | Task Scheduler batch file (updated) |
| `scripts/tests/test_hermes_cleanup.py` | 52 TDD tests (29 new v2 + 23 original) |

## Usage

### Quick cleanup (kill all stale processes)
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py
```

### Dry-run (see what would be killed)
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --dry-run
```

### Kill specific port
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --port 11111
```

### Kill specific process
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --name mcp-tradier
```

### Profile-specific cleanup
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_cleanup.py --profile hermes-trading
```

### Full status check
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_startup.py --status
```

### Clean start (cleanup + launch)
```bash
python C:/Users/germi/AppData/Local/hermes/scripts/hermes_clean_start.py --profile all
```

## Services Cleaned (v2 — includes Desktop app)

| Service | Kill Strategy | Target |
|---------|--------------|--------|
| alpaca-mcp | process_name | alpaca-mcp-server.exe |
| moomoo-mcp | process_name | moomoo-api-mcp.exe |
| tradier-mcp | process_name | mcp-tradier.exe |
| mcp-time | process_name | mcp-server-time.exe |
| copilotkit-mcp | process_name | copilotkit_mcp_bridge |
| chrome-debug | port | 9222 |
| moomoo-opend | port | 11111 |
| omniroute | port | 20128 |
| copilotkit-api | port | 4201 |
| copilotkit-rt | port | 4401 |
| fib-station | port | 5000 |
| hermes-desktop | process_name | Hermes (Electron) |
| hermes-cli | process_name | hermes (CLI) |
| gateway | process_name | pythonw.exe |

## v2 New Features

### Desktop App (Electron) Cleanup
Hermes Desktop spawns Electron instances that multiply across sessions. The cleanup
now detects and kills them by process name. Desktop is NOT in the safe-mode skip set
(unlike gateway/infra) — duplicate Desktop instances are the #1 cause of process
proliferation.

### Post-Kill Port Verification
After killing a process on a port, `verify_port_released(port, timeout=5)` polls
netstat to confirm the port is actually free before returning. Prevents race conditions
where a new process starts before the OS releases the port.

### Process Tree Killing
`kill_pids()` uses `taskkill /T` (tree kill) to terminate child processes along with
the parent. Prevents orphaned child processes surviving parent MCP kills.

### Process Inventory
`get_process_inventory()` counts all Hermes-related processes by category (python,
pythonw, hermes-desktop, hermes-cli, node, chrome) in a single batched PowerShell
query. Used by `status_all()` for before/after reporting.

### Gateway Consolidation
`check_service("gateway")` now detects BOTH pythonw.exe (old gateway) AND Hermes
Desktop (Electron) instances. If Desktop is alive, gateway status = "running" —
prevents Task Scheduler from launching a second gateway.

### StartupLog Count Field
`StartupLog.record()` now extracts kill counts from detail strings ("killed 5 pid(s)")
and includes a `count` field in each entry. Fixes the `e["count"]` KeyError that
crashed `start_profile()`.

## Cron Job Stagger Pattern

Health checks run every 15 minutes with 3-minute stagger:
- tradier: :03, :18, :33, :48
- moomoo: :06, :21, :36, :51
- alpaca: :09, :24, :39, :54
- orchestrator: :12, :27, :42, :57

## Task Scheduler

The `Hermes_Gateway` task runs `Hermes_Gateway.cmd` on login:
1. Runs `hermes_cleanup.py` to kill stale processes
2. Waits 3 seconds for ports to release
3. Checks if gateway is already running
4. Launches gateway if not running

## Pitfalls

- **Desktop app is the #1 proliferation source.** Each Hermes Desktop session spawns Electron instances (ProcessName "Hermes") that multiply across sessions. The cleanup script now kills these, but Desktop users should close stale windows before starting new sessions.
- **MCP process proliferation:** Each profile's gateway connection spawns MCP instances. With 5 profiles, you get 5x duplicates. The cleanup script kills ALL instances before starting fresh.
- **Port release delay:** After killing a process, the OS may take 5-10 seconds to fully release the port. `verify_port_released()` polls netstat for up to 5 seconds. If a port is still bound after verification, the 10-second COOLDOWN_SECONDS provides additional buffer.
- **pythonw.exe is invisible:** The gateway runs as pythonw.exe (no console window). Check with `tasklist /FI "IMAGENAME eq pythonw.exe"` not `tasklist /FI "IMAGENAME eq python.exe"`.
- **Stale gateway_state.json:** If agents show Idle, check that `gateway_state.json` has `gateway_state='running'`. A stale 'stopped' from a dead PID causes all agents to show Idle.
- **Exit-75 loop-liveness deaths are not always wedges:** `gateway.shutdown_watchdog` hard-exits after 3 missed probes (~90-120s). On a starved Windows host the dump itself can take 10-40s (compare the `CRITICAL` timestamp in `gateway.log` with `fired_at` in `logs/gateway-shutdown-watchdog.log`) and the monitored loop stack often sits in trivial code (`asyncio.sleep`, a property access). That is host starvation, not a frozen loop. Widen the supported config knobs with `hermes config set gateway.loop_watchdog_probe_interval_s 60`, `..._probe_timeout_s 30`, `..._max_strikes 6` (≈9 min tolerance, genuine wedges still restart). Verify with `hermes config get gateway` and `load_gateway_config()` in a fresh process; a running gateway needs a restart to pick up the change. The `A gateway already owns this host ... not published yet` refusal is a transient ownership guard during that restart: check `hermes gateway status` and re-run `hermes gateway run` once the new process answers `identify`. When the CLI itself stalls, probe the socket directly: run `identify_gateway(Path(home), timeout=5)` from `gateway.control_socket` with the Hermes venv python — it returns `pid`, `state=ready` and `served_profiles` even while `hermes gateway status` is still hanging.
- **Static method patching in tests:** `ProcessKiller._run` is a `@staticmethod`. In tests, patch at class level: `patch.object(ProcessKiller, '_run')`, NOT `patch.object(instance, '_run')`.
- **ProcessInventory batch query:** Uses a single PowerShell query for speed. Desktop/CLI categorization relies on path matching — if Hermes is installed in an unusual location, counts may be off.

## Running Tests

```bash
python C:/Users/germi/AppData/Local/hermes/scripts/tests/test_hermes_cleanup.py
```

Expected: 52/52 tests pass.
