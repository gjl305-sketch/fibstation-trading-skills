# FiboStack Dual-Service Launch Pattern (2026-07-26)

## Overview

The working production launch pattern for the full Fib Station + CopilotRuntime stack:

```
Windows Logon
  → FiboStack.vbs (Startup folder)
     → Start Docker Desktop silently
     → Sleep 10s (Docker settles)
     → start-fib-station.ps1
        → Wait for port 5000
        → Start Fib Station windows_fib_station_server.py
        → Wait for port 3001
        → Start CopilotRuntime via launch.sh
        → Open browser (unless -NoBrowser)
```

## Files

| File | Location | Purpose |
|------|----------|---------|
| `FiboStack.bat` | `C:\Users\germi\Desktop\` | Desktop shortcut entry point |
| `FiboStack.vbs` | `C:\Users\germi\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\` | Auto-launch on Windows logon |
| `start-fib-station.ps1` | `trading-system-overhaul-2026-07-23\scripts\` | PowerShell launcher (port cascade) |
| `launch.sh` | `trading-system-overhaul-2026-07-23\copilot-runtime\` | Bash launcher for CopilotRuntime |

## Key Implementation Details

### start-fib-station.ps1 Port Cascade

```powershell
function Test-Port($port) {
    try {
        $res = Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "http://127.0.0.1:$port/api/health"
        return $res.StatusCode -eq 200
    } catch { return $false }
}

# 1. Start Fib Station on 5000
if (-not (Test-Port 5000)) {
    $env:FIB_AUTO_EXECUTE = '1'
    # Source .env for credentials
    # Launch pythonw.exe (silent, no console window)
    Start-Process -FilePath $py -ArgumentList @($server) -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError ($log -replace '\.log$', '.err.log')
    # Wait for port 5000 (up to 30s)
}

# 2. Start CopilotRuntime on 3001
if (-not (Test-Port 3001)) {
    Start-Process -FilePath 'C:\Program Files\Git\bin\bash.exe' -ArgumentList @('-c', "cd '$runtimeDir' && bash launch.sh") -WorkingDirectory $runtimeDir -WindowStyle Hidden -RedirectStandardOutput $runtimeLog
    # Wait for port 3001 (up to 60s)
}
```

### CopilotRuntime launch.sh

```bash
#!/usr/bin/env bash
RUNTIME_DIR="$(cd "$(dirname "$0")" && pwd)"

# Alpaca keys inherited from global env or profile .env
# Tradier credentials hardcoded (sandbox + prod)
export TRADIER_SANDBOX_TOKEN="REPLACE_WITH_TRADIER_SANDBOX_TOKEN"
export TRADIER_ACCOUNT_ID="VA80592611"
export TRADIER_PROD_TOKEN="REPLACE_WITH_TRADIER_PROD_TOKEN"
export TRADIER_ENV="sandbox"
export TRADIER_LIVE_TRADING="0"

# OpenRouter for BuiltInAgent (NOT OmniRoute)
export OPENAI_BASE_URL="https://openrouter.ai/api/v1"
export OPENAI_API_KEY="${OPENROUTER_API_KEY}"
export COPILOTKIT_TELEMETRY_DISABLED="true"

exec node server.mjs
```

### server.mjs Critical Pattern

**Env MUST be set BEFORE import:**
```javascript
// Set env BEFORE importing CopilotKit — routes through OpenRouter
process.env.OPENAI_BASE_URL = "https://openrouter.ai/api/v1";
process.env.OPENAI_API_KEY = process.env.OPENROUTER_API_KEY || "...";
process.env.COPILOTKIT_TELEMETRY_DISABLED = "true";

import { CopilotRuntime, createCopilotRuntimeHandler, BuiltInAgent, defineTool } from "@copilotkit/runtime/v2";
// ... rest of imports
```

If env is set after import, it has no effect — runtime captures env at load time.

### MCP Apps Configuration

```javascript
const mcpApps = {
  alpaca: { command: "uvx", args: ["alpaca-mcp-server"] },
  // moomoo: connects via OpenD (port 11111) — not an MCP server
  // tradier: handled via defineTool above (no local stdio MCP server available)
};
```

### defineTool for Tradier (no stdio MCP)

```javascript
const tradierQuotes = defineTool({
  name: "tradier_quotes",
  description: "Get real-time quotes via Tradier API",
  parameters: z.object({
    symbols: z.string().describe("Comma-separated symbols"),
    live: z.boolean().default(false).describe("Use production (live) data"),
  }),
  handler: async ({ symbols, live }) => {
    const token = live ? TRADIER_PROD_TOKEN : TRADIER_SANDBOX_TOKEN;
    const base = live ? "https://api.tradier.com/v1" : "https://sandbox.tradier.com/v1";
    const url = `${base}/markets/quotes?symbols=${encodeURIComponent(symbols)}`;
    const res = await fetch(url, { headers: { Authorization: `Bearer ${token}`, Accept: "application/json" } });
    if (!res.ok) return { error: `Tradier API error: ${res.status}`, details: await res.text().catch(() => "") };
    return { quotes: await res.json() };
  },
});
```

### Moomoo Bridge Tool

```javascript
const BRIDGE_BASE = "http://127.0.0.1:5000";
const moomooBridge = defineTool({
  name: "moomoo_account",
  description: "Get Moomoo account via Python bridge",
  parameters: z.object({}),
  handler: async () => {
    try {
      const res = await fetch(`${BRIDGE_BASE}/api/hermes/moomoo/account`, { signal: AbortSignal.timeout(5000) });
      if (!res.ok) return { error: `Bridge error: ${res.status}` };
      return { account: await res.json() };
    } catch (e) { return { error: `Moomoo bridge unreachable: ${e.message}` }; }
  },
});
```

## Verified Endpoints

| Service | URL | Status |
|---------|-----|--------|
| Fib Station UI | http://127.0.0.1:5000 | ✅ |
| Fib Station Health | http://127.0.0.1:5000/api/health | ✅ |
| Hermes Bridge Health | http://127.0.0.1:8081/api/hermes/health | ✅ |
| CopilotRuntime Health | http://127.0.0.1:3001/api/health | ✅ |
| A2UI Frontend | http://127.0.0.1:3001/ | ✅ |
| A2UI Bridge | http://127.0.0.1:3001/a2ui-bridge.html | ✅ |
| CopilotKit AG-UI | http://127.0.0.1:3001/api/copilotkit/ | ✅ |
| AG-UI Info | http://127.0.0.1:3001/api/copilotkit/info | ✅ |

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Port 3001 EADDRINUSE | Another Node process on 3001. Kill: `taskkill /F /PID <pid>` |
| CopilotRuntime 404 on /api/copilotkit | Check server.mjs routing: `copilotPath` mapping handles `/api/copilotkit` and `/api/copilotkit/` |
| Moomoo tool returns "bridge unreachable" | Ensure Fib Station (5000) is up — moomoo tool proxies through it |
| Alpaca MCP not spawning | Check `uvx alpaca-mcp-server` works in PATH; verify APCA_API_KEY_ID/SECRET in env |
| Docker Desktop not starting from VBS | Run `Set-Service com.docker.service -StartupType Automatic` as Admin once |
| Pythonw.exe not found | Falls back to python.exe; check Hermes venv at `AppData\Local\hermes\hermes-agent\venv\Scripts\pythonw.exe` |

## Manual Launch (for debugging)

```bash
# Terminal 1: Fib Station (port 5000)
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23
python scripts/windows_fib_station_server.py

# Terminal 2: Hermes Bridge (port 8081) - auto-proxied by Fib Station
python hermes-bridge.py

# Terminal 3: CopilotRuntime (port 3001)
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23/copilot-runtime
bash launch.sh
```

## Data Flow

```
Browser → 5000 (Fib Station)
  ├─ Static: index.html, support.js, assets
  ├─ /api/hermes/* → proxied to 8081 (Hermes Bridge)
  │   ├─ Alpaca: account, positions, orders, bars, portfolio history
  │   ├─ Moomoo: account, quote, movers (via OpenD 11111)
  │   ├─ Tradier: quotes, account, orders (via REST)
  │   ├─ Stats, trades, decision-log, scanner, agents, news-feed
  │   └─ Finnhub/Yahoo quotes (fallback)
  └─ /api/copilot/execute, /api/agent/chat → legacy endpoints

Browser → 3001 (CopilotRuntime)
  ├─ Static: A2UI dist (index.html, assets)
  ├─ /a2ui-bridge.html → overlay with iframe to 3001/
  ├─ /api/copilotkit/ → AG-UI protocol (SSE)
  │   ├─ BuiltInAgent (deepseek-v4-flash via OpenRouter)
  │   ├─ Tools: tradier_quotes, tradier_account, tradier_orders, moomoo_account, moomoo_quote
  │   └─ MCP Apps: alpaca (uvx)
  └─ /api/health → runtime health
```