# Windows Fib Station Integration — Reference

## Session: 2026-07-13 — FiboStation Single-Process Verification

**Context:** Validated the Windows-native unified server architecture running both DC frontend and Hermes API bridge on port 5000.

## Key Findings

### Architecture Confirmed
- **Single process** (`windows_fib_station_server.py`, PID 16668) serves:
  - DC frontend at `http://127.0.0.1:5000/`
  - Hermes API at `http://127.0.0.1:5000/api/hermes/*`
  - CopilotKit at `http://127.0.0.1:5000/api/copilot/*`
- No separate Docker bridge container needed

### Verified Endpoints (all working)
| Endpoint | Response |
|----------|----------|
| `GET /api/hermes/health` | `{"status":"ok","service":"fib-station-windows","bridge_mode":"in-process"}` |
| `GET /api/hermes/account` | Alpaca paper account: equity $89,163, buying power $221,784 |
| `GET /api/hermes/positions` | 3 short positions (CRNX, FBRX, TRAX) |
| `GET /api/hermes/agents` | 4 agents (default, hermes-trading, moomoo, tradier) — 3 active |
| `GET /api/hermes/stats` | 665 trades, 39.5% win rate |
| `GET /api/hermes/moomoo/account` | SIMULATE $1M+ margin with AAPL/SPY |
| `GET /api/hermes/moomoo/quote?symbol=AAPL` | L2 quote: $315.32, bid/ask 314.96/314.98 |

### MCP Server Status (all 8 running)
| Server | Port | Status |
|--------|------|--------|
| alpaca | stdio | ✅ |
| chrome-devtools | 9222 | ✅ |
| mcp-time | stdio | ✅ |
| moomoo | stdio | ✅ |
| ruflo | stdio | ✅ |
| tradier | stdio | ✅ |
| copilotkit | stdio | ✅ |
| omniroute | 20128 (SSE) | ✅ (Docker container started) |

### Active Profile Architecture (3 agents on FiboStation)
| Agent ID | Profile | Role | Execution Broker |
|----------|---------|------|------------------|
| `default` | `default` | Hermes-Overseer (CLI) | N/A (read-only) |
| `hermes-trading` | `hermes-trading` | Equity + Crypto | Alpaca |
| `moomoo` | `moomoo` | Moomoo L2 → Alpaca | Alpaca |

### Startup Commands Used
```bash
# Start FiboStation (Windows-native)
cd /c/Users/germi/OneDrive/Desktop/fib-station-main
python scripts/windows_fib_station_server.py

# Start OmniRoute (Docker)
docker start omniroute

# Start Chrome DevTools MCP
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\Users\germi\AppData\Local\Temp\chrome-debug"
```

### Files Confirmed
```
fib-station-main/
├── scripts/windows_fib_station_server.py   # Main server (95KB)
├── scripts/hermes-bridge.py                # Bridge functions (41KB)
├── scripts/hermes_bridge_ext.py            # Extended bridge (75KB)
├── scripts/fibo_dashboard_server.py        # Dashboard v2 DC (17KB)
├── index.html                              # DC frontend (317KB)
├── support.js                              # DC runtime (61KB)
├── image-slot.js                           # DC component (33KB)
└── tests/test_windows_fib_station_server.py # TDD suite (7 tests)
```

### Pitfalls Avoided
1. **Headroom removed** — No longer using port 8787 (purged 2026-07-05)
2. **Dashboard v3 terminated** — Port 8767 now serves v2 DC via Python HTTP
3. **No duplicate processes** — Single FiboStation handles frontend + bridge
4. **Moomoo OpenD shared** — Port 11111 connects once, used by multiple profiles

### Verification Checklist
- [x] FiboStation health endpoint returns `status: ok`
- [x] Alpaca account data shows live paper trading balance
- [x] 3+ agents report `status: active` on `/api/hermes/agents`
- [x] Moomoo SIMULATE account shows $1M+ margin with AAPL/SPY
- [x] Moomoo L2 quotes return bid/ask/volume for AAPL
- [x] OmniRoute container running on 20128
- [x] Chrome DevTools responding on 9222
- [x] Honcho API on 8000
- [x] CopilotKit on 4201

---

## Overview (Original)

The Windows Fib Station server is a single Python process that:
- Serves the Fib Station DC frontend (`index.html`, `support.js`, `image-slot.js`)
- Exposes Hermes trading data via `/api/hermes/*` endpoints by calling the in-process Hermes bridge
- Provides health checks, cron aggregation, and CopilotKit integration
- Runs on a user-specified port (default 5000)

## Key Features

### 1. Unified Frontend + Data Bridge
- No separate bridge container needed; everything runs in one process
- Reduces failure points and simplifies troubleshooting
- Maintains compatibility with existing DC frontend expectations

### 2. Hermes Data Integration
The server automatically discovers and uses:
- **Alpaca REST API** for account, positions, orders, trades, portfolio history
- **Honcho API** for cross-session memory and peer card data
- **CopilotKit APIs** for agent intelligence and streaming
- **Moomoo OpenD** (via localhost:11111) for Level 2 market data
- **Tradier stream** for real-time market data
- **Finnhub** for news and quotes (via environment variable)

### 3. Cron Aggregation
- `/api/hermes/cron` reads `jobs.json` from **all** Hermes profiles
- Returns aggregated job counts and per-profile details
- Enables the dashboard to show a unified view of all scheduled tasks

### 4. CopilotKit Endpoints
- `/api/copilot/execute` and `/api/agent/chat` proxy to OpenRouter via the bridge
- Includes graceful fallback when no OpenRouter API key is configured

## File Structure

```
fib-station-main/
├── index.html                  # DC frontend
├── support.js                  # DC runtime
├── image-slot.js               # DC image slot component
├── scripts/
│   ├── windows_fib_station_server.py   # Main server
│   └── hermes-bridge.py                # Hermes data bridge (imported as module)
└── tests/
    └── test_windows_fib_station_server.py   # TDD test suite
```

## Usage

### Start the Server
```bash
cd /path/to/fib-station-main
python scripts/windows_fib_station_server.py --port 5000
```

### Verify Endpoints
```bash
# Health check
curl http://localhost:5000/api/health

# Frontend
curl -s http://localhost:5000/ | grep -c "<x-dc>"

# Hermes data
curl http://localhost:5000/api/hermes/account

# Cron data
curl http://localhost:5000/api/hermes/cron

# CopilotKit
curl -X POST http://localhost:5000/api/copilot/execute \
  -H "Content-Type: application/json" \
  -d '{"instruction":"Summarize trading status","context":{"agent":"hermes"}}'
```

## Configuration

### Environment Variables
- `FIB_STATION_HOST` (default: `0.0.0.0`)
- `FIB_STATION_PORT` (default: `5000`)
- `FINNHUB_API_KEY` (optional, for news/quotes)

### Hermes Configuration
Ensure your Hermes profiles have:
- `config.yaml`: `model.provider=openai-api`, `base_url=http://localhost:8787/v1`
- `.env`: Required API keys (ALPACA_API_KEY, MOOMOO_*, TELEGRAM_BOT_TOKEN)
- Running containers: Honcho (`germi-deriver-1`, `germi-api-1`), CopilotKit, Moomoo OpenD

## Advantages Over Docker Bridge

| Aspect | Windows Fib Station | Docker Bridge |
|--------|-------------------|---------------|
| **Complexity** | Single process, no containers | Multiple containers, networking |
| **Failure Points** | Fewer (one process) | More (container orchestration) |
| **Resource Usage** | Lower (no container overhead) | Higher (container layers) |
| **Startup Time** | Faster (direct Python execution) | Slower (container startup) |
| **Debugging** | Standard Python logs | Requires docker logs inspection |
| **Port Conflicts** | Single port to manage | Multiple container ports |
| **Data Freshness** | Direct API calls, no caching lag | Same, but adds network hop |

## Troubleshooting

### Server Fails to Start
1. Check port availability: `netstat -ano | findstr :5000`
2. Verify Python dependencies: `pip install pytest` (for tests)
3. Ensure Hermes bridge can be imported: check `hermes-bridge.py` syntax

### No Data in API Endpoints
1. Verify Hermes services are running:
   - Honcho: `curl http://127.0.0.1:8000/health`
   - CopilotKit: `curl http://127.0.0.1:4201/health`
   - Moomoo OpenD: `nc -z localhost 11111 && echo "open"`
2. Check API keys in profile `.env` files
3. Review server logs for import or connection errors

### Frontend Shows Errors
1. Ensure DC files (`index.html`, `support.js`, `image-slot.js`) are present
2. Verify MIME types are served correctly (`.js` as `application/javascript`)
3. Check browser console for specific error messages

## TDD Verification

Run the test suite to confirm all endpoints behave as expected:
```bash
cd /path/to/fib-station-main
python -m pytest tests/test_windows_fib_station_server.py -v
```
All 7 tests should pass, validating:
- Frontend serving
- JavaScript MIME types
- Health endpoint JSON
- Hermes API JSON responses (not SPA HTML)
- Cron endpoint aggregation
- SPA fallback behavior
- CopilotKit endpoint contract

## Future Enhancements

1. **WebSocket Streaming** - Add real-time ticker updates via Socket.IO or SSE
2. **Dynamic Agent Discovery** - Read `personal.md` from each profile to auto-list agents
3. **Persistent Settings** - Expose `/api/hermes/settings` endpoint for runtime configuration
4. **HTTPS Support** - Add TLS termination via reverse proxy or built-in SSL
5. **Plugin Architecture** - Allow adding custom data sources via plug-in modules