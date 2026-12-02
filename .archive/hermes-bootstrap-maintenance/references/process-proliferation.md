# Process Proliferation — Hermes MCP Server Duplication

## Pattern

Each Hermes session/tab spawns its own MCP server processes. Multiple tabs → N× duplicates of:
- alpaca-mcp-server
- moomoo-api-mcp  
- mcp-tradier
- mcp-server-time
- copilotkit_mcp_bridge

## Diagnosis

```powershell
(Get-CimInstance Win32_Process -Filter "Name='python.exe'").Count
Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%alpaca-mcp-server%'" | Select-Object ProcessId
Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%moomoo-api-mcp%'" | Select-Object ProcessId
```

Expected: 1-2 per MCP type. If 4+, duplicates present.

## Kill Pattern

Keep 1 of each type:
```powershell
Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%alpaca-mcp-server%'" | Select-Object -Skip 1 | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```
Emergency: `taskkill /F /IM "alpaca-mcp-server.exe"` kills all — respawns on next session need.

## Stale Process Types
| Type | Why it lingers |
|------|----------------|
| `hermes_cli.main serve` | Tab left open, session disconnected |
| `tui_gateway.slash_worker` | Session ended, process not cleaned |
| `*.mcp-*` | Spawned per profile, accumulate with tabs |

## Root Cause
Each Hermes tab gets own backend session. That session spawns MCP per active profile config. Multiple tabs = multiple MCP stacks. No shared pool.

## Prevention
- Close stale desktop tabs properly
- Keep under 10-12 python.exe for normal operation
