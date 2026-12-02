---
name: hermes-trading-architecture
description: "Deploy and manage the 4-profile Hermes trading architecture with profile mapping, state sync, shared infrastructure, and DC-based dashboard."
version: 1.4.0
author: Hermes
platforms: [windows]
---

# Hermes Trading Architecture

Manages the **4-profile Hermes trading architecture** running on Windows with Hermes Agent Framework:

- **Fib Station** (port 5000) — Python server (`scripts/windows_fib_station_server.py`) at `C:\Users\germi\OneDrive\Desktop\fib-station-main`, serves DC frontend + Hermes bridge in-process (all API routes handled natively). Start with: `cd fib-station-main && python scripts/windows_fib_station_server.py --port 5000`
- **Hermes Bridge** (port 8081) — Standalone Python data bridge (`hermes-bridge.py`) at fib-station-main. Only needed when external consumers need port 8081 separately — the Windows Fib Station server integrates bridge modules directly.
- **OmniRoute** (port 20128) — Docker container for AI gateway + MCP server (37 tools, 13 scopes)
- **Moomoo OpenD** (port 11111) — shared L2 data connection
- **CopilotKit** (ports 4201/5432/6379) — agent intelligence stack
- **Honcho** (4 containers) — cross-session memory
- **Ruflo** — AgentDB, neural trader, swarm, autopilot

**NOTE**: The fibo_dashboard_server.py (port 8767) is a separate stale Python dashboard that uses old Alpaca snapshot data (can be hours stale). It was killed on 2026-07-15 and should NOT be restarted. The canonical stack is Hermes Bridge (8081) → Fib Station (5000).

**Legacy (configured but INACTIVE):** 6-profile Hermes architecture (default, hermes-trading, cloudforge, alpaca-crypto, jarvis, moomoo) exists in config. Only the 3 agents below are actively running.

## When to Use
- Bootstrapping the trading stack from scratch
- Adding a new trading agent/profile
- Debugging agent-to-profile mapping issues
- Enforcing cross-agent state synchronization

## Prerequisites
- Hermes Agent installed with profiles support
- Moomoo OpenD running on localhost:11111
- CopilotKit Intelligence Docker stack (optional) on port 4201
- Dashboard on port 5000 (Windows Fib Station server — NOT 8767; the 8767 Python dashboard was killed 2026-07-15 as stale)
- Telegram bots created via @BotFather
- Chrome DevTools MCP on port 9222 (launch with `--remote-debugging-port=9222`)

## Active Agent Architecture (3 Agents on FiboStation port 5000)

| Agent ID | Profile | Role | Brokers | Execution Broker | Telegram Bot |
|----------|---------|------|---------|------------------|--------------|
| `default` | `default` | **Hermes-Overseer** (CLI orchestration) | Alpaca, Moomoo, Tradier | N/A (read-only) | @windowhermes_bot |
| `hermes-trading` | `hermes-trading` | **Fib Station Overseer** (official overseer; equity + crypto trader) | Alpaca | Alpaca | @Hermetrading_bot |
| `moomoo` | `moomoo` | **Moomoo L2 Confirm → Alpaca Execution** | Moomoo + Alpaca | Alpaca | @MoneyMakingMoo_Bot |

**Inactive/Configured but not running:** `tradier` profile (Tradier brokerage), `cloudforge` (scheduler), `alpaca-crypto` (merged into hermes-trading), `jarvis` (voice agent)

All 3 agents share the **Fib Station + Hermes Bridge stack**:

- **Fib Station** (port 5000): **Python server** (`scripts/windows_fib_station_server.py`) at `C:\Users\germi\OneDrive\Desktop\fib-station-main`. Serves the **vanilla `index.html` dashboard** (a custom "DC" SC-template engine compiled by `support.js` — NOT React/Vite) and handles all `/api/hermes/*` routes in-process. The root `index.html` is the LIVE file; `dist/index.html` is stale and unused. Do NOT "upgrade" the frontend to React — the user explicitly wants the vanilla HTML kept.
- **Hermes Bridge** (port 8081): Python data bridge (`hermes-bridge.py` at fib-station-main). Serves live data from:
  - **Alpaca** — `/api/hermes/account`, `/api/hermes/positions`, `/api/hermes/orders`, `/api/hermes/alpaca/*`
  - **Finnhub** — `/api/hermes/finnhub/quote?symbol=X` (live quotes, requires `FINNHUB_API_KEY` env var)
  - **Yahoo Finance** — `/api/hermes/yahoo/quote?symbol=X` (yfinance fallback, no API key needed)
  - **Moomoo** — `/api/hermes/moomoo/quote` (requires OpenD on 11111)
  - **Scanner results** — `/api/hermes/scanner`, `/api/hermes/news-feed`, `/api/hermes/scan-results`

**IMPORTANT**: The `fibo_dashboard_server.py` in `scripts/` (port 8767) is a separate stale Python dashboard that uses old Alpaca snapshot data (can be hours stale). It is NOT the canonical stack. Always use the Fib Station (port 5000) for live data.

## Live Data Sources

## Live Data Sources

The Fib Station bridge provides TWO independent live data sources, each with different characteristics:

### Finnhub (Primary)
- **Endpoint**: `/api/hermes/finnhub/quote?symbol=VEEE`
- **Requires**: `FINNHUB_API_KEY` env var on the Hermes Bridge process
- **Key location**: `C:\\Users\\germi\\OneDrive\\Desktop\\fib-station-main\\.env` (line: `FINNHUB_API_KEY=...`)
- **⚠️ CRITICAL**: The `FINNHUB_API_KEY` must be passed as a process env var when starting the bridge. The `.env` file has it but `get_finnhub_quote()` uses `os.environ.get()` directly (NOT the `_getenv()` fallback). Without it, the bridge returns `{"error":"FINNHUB_API_KEY not configured"}`.
- **Start command**: `FINNHUB_API_KEY="..." python hermes-bridge.py --port 8081`
- **Data**: Current price (`c`), high/low/open (`h`/`l`/`o`), previous close (`pc`), change (`d`), change % (`dp`)
- **Rate limit**: Free tier — 60 calls/minute
- **News**: `/api/hermes/finnhub/news?symbol=VEEE`
- **Symbol param**: Takes `?symbol=X` (singular, one symbol per call). Do NOT use `symbols=X,Y` (plural) — it will default to AAPL.

### Yahoo Finance (Fallback)
- **Endpoint**: /api/hermes/yahoo/quote?symbol=VEEE
- **Requires**: yfinance Python package (no API key)
- **Data**: Same fields as Finnhub + source: "yfinance" in response
- **Response format**: {"symbol":"VEEE","c":33.9,"dp":-11.97,"source":"yfinance"}
- **Added to bridge**: 2026-07-15 -- get_yahoo_quote() function + route handler in hermes-bridge.py

### Moomoo (via SDK -> OpenD)
- **Endpoint**: /api/hermes/moomoo/quote?symbols=US.AAPL,US.TSLA
- **Requires**: Moomoo OpenD running on port 11111, SDK installed in Hermes venv
- **Response**: {"data":[{"symbol":"US.AAPL","latest_price":327.5,"bid_price":327.75,"ask_price":327.8,"volume":60957644}]}
- **Fields**: latest_price, bid_price, ask_price, volume, timestamp
- **Account**: /api/hermes/moomoo/account -- returns SIMULATE margin account 2366537
- **Symbol format**: US.AAPL (US. prefix required for US stocks)
- **Note**: Uses Moomoo Python SDK (OpenQuoteContext.get_market_snapshot()), NOT a REST API. The SDK communicates with OpenD via protobuf/TCP. The bridge wraps it as REST. Some SDK methods (get_top_movers_rank, get_us_pre_market_rank) may fail with "Unknown protocol ID" -- these use a newer protocol version than the installed SDK. But get_market_snapshot works reliably.

### Data Freshness Hierarchy
When verifying positions or prices, use this priority:
1. **Finnhub** (fastest, most reliable during market hours)
2. **Yahoo Finance** (good fallback, no key needed)
3. **Alpaca** (positions + account only — prices can be hours stale, especially pre-market and after-hours)

**Never trust Alpaca snapshot prices as real-time market data.** Alpaca snapshots from `/v2/stocks/snapshots` can return Friday's close on Monday morning. Always cross-reference with Finnhub or Yahoo.

### Starting the Data Stack
```bash
# 1. Start Fib Station (port 5000) — canonical server, handles everything
cd C:/Users/germi/OneDrive/Desktop/fib-station-main
python scripts/windows_fib_station_server.py --port 5000 --host 127.0.0.1

# 2. Verify
curl http://localhost:5000/api/hermes/account
curl http://localhost:5000/api/hermes/quotes?symbols=BTC,ETH

# NOTE: The standalone hermes-bridge.py on port 8081 is only needed if
# external consumers require a separate bridge. The Windows server
# integrates bridge modules directly.
```

### Starting Fib Station on Custom Port
The Windows Fib Station server takes `--port` as a CLI argument:
```bash
python scripts/windows_fib_station_server.py --port 5000 --host 127.0.0.1
```

## MCP Servers (8 Total)

| Server | Transport | Endpoint | Tools | Notes |
|--------|-----------|----------|-------|-------|
| **alpaca** | stdio | — | 20+ | uvx alpaca-mcp-server |
| **chrome-devtools** | HTTP | --browserUrl | 29 | npx chrome-devtools-mcp |
| **mcp-time** | stdio | — | 2 | uvx mcp-server-time |
| **moomoo** | stdio | — | 15+ | uvx moomoo-api-mcp |
| **ruflo** | stdio | — | 95+ | npx @claude-flow/cli mcp start |
| **tradier** | stdio | — | 10+ | uvx mcp-tradier |
| **copilotkit** | stdio | — | 2 | venv python bridge |
| **omniroute** | **SSE** | `http://localhost:20128/api/mcp/sse` | **37** | **13 scopes: provider routing, compression, quota, API keys, endpoints** |

OmniRoute MCP is enabled via Dashboard → Endpoints → MCP Server. Auth: Bearer `REPLACE_WITH_OMNIROUTE_API_KEY`.

## Shared Infrastructure
- **Moomoo OpenD**: Single connection on 11111, shared by hermes-trading (L2 confirm) and moomoo (execution)
- **Headroom Proxy**: PURGED 2026-07-05 (removed)
- **Fibo Dashboard v2 DC**: Port 8767, Python HTTP server serving DC HTML + live API. Replaces Docker-based dashboard-v3.
- **Ruflo MCP**: AgentDB, neural trader, swarm, autopilot
- **Honcho**: Cross-session memory, contextCadence=1
- **OmniRoute**: Port 20128, Docker, 237 providers, RTK+Caveman compression, auto-fallback

## Trading System Health Check (Operational Procedure)

When the user says "check trading bots" / "make sure everything is live" / "are bots trading", run this systematic verification in order:

### Step 1: Broker Accounts (via MCP)
```python
# Alpaca — account status, positions, open orders, recent fills
mcp__alpaca__get_account_info()      # equity, buying_power, status
mcp__alpaca__get_clock()             # is_open, next_open/close
mcp__alpaca__get_all_positions()     # open positions with P&L
mcp__alpaca__get_orders(status="open")  # pending orders
mcp__alpaca__get_account_activities(activity_types=["FILL"], page_size=5)  # recent trades
```

### Step 2: Profile Cron Jobs
```bash
# Default profile (10 jobs)
cronjob action='list'

# Profile-specific jobs (read from profile cron dir)
cat ~/.hermes/profiles/moomoo/cron/jobs.json | python -c "
import json,sys
data=json.load(sys.stdin)
for j in data.get('jobs',[]):
    print(f\"{j['name']:40s} enabled={j.get('enabled')} schedule={j.get('schedule',{}).get('display','?')} last={j.get('last_status','never')}\")"

cat ~/.hermes/profiles/hermes-trading/cron/jobs.json | python -c "..."  # same
```

### Step 3: Infrastructure Ports
```bash
netstat -ano | grep -E ":(5000|8081|8767|11111|4201|20128|9222) " | grep LISTENING
docker ps --format "table {{.Names}}\t{{.Status}}" | grep -iE "honcho|omni|copilot"
```

### Step 4: Process Audit (if user asks about process count)
```bash
tasklist 2>/dev/null | grep -iE "hermes|python|node" | wc -l
# Breakdown by type:
tasklist 2>/dev/null | grep "Hermes.exe" | wc -l   # Desktop app
tasklist 2>/dev/null | grep "python.exe" | wc -l    # Gateways + scripts + MCP
tasklist 2>/dev/null | grep "node.exe" | wc -l      # Ruflo + Chrome DevTools
docker ps -q | wc -l                                 # Docker containers
```

**Expected process counts (healthy system):**
- Hermes.exe: 5-6 (desktop app + gateway processes)
- python.exe: 25-35 (3 gateway pairs + MCP servers per-profile + scripts)
- node.exe: 5-7 (Ruflo MCP + Chrome DevTools + children)
- Docker: 16-20 (4 Honcho + 12 knowledge + OmniRoute + CopilotKit)

### Step 5: Summary Report Format
```
ALPACA — LIVE/NOT LIVE
  Account: STATUS, $EQUITY equity, $BUYING_POWER buying power
  Market:  OPEN/PRE-MARKET/CLOSED (next open/close)
  Positions: N open (list with P&L)
  Open Orders: N (list)
  Last Fills: recent activity
  Cron Jobs: all running / list errors

MOOMOO — OPEND UP/DOWN
  OpenD:   LISTENING/DOWN on :11111
  Cron Jobs: list status

TRADIER — MCP OK/BROKEN
  (error details if broken)

INFRASTRUCTURE
  Port checks: list UP/DOWN for each service
  Docker: N containers healthy
```

## Procedure

### 1. Create/Verify Profiles
```bash
# Check existing profiles
hermes profile list

# Create missing profiles (if any)
hermes profile create tradier --clone-from hermes-trading
```

### 2. Configure Each Profile
For each profile directory `~/.hermes/profiles/<name>/`:
- `config.yaml`: model.provider=openai-api, base_url=http://localhost:20128/v1 (OmniRoute), toolsets includes omniroute
- `.env`: API keys (ALPACA_API_KEY, MOOMOO_*, TRADIER_*, TELEGRAM_BOT_TOKEN, OMNIROUTE_API_KEY, XAI_API_KEY)
- `SOUL.md`: Agent identity with synchronization policy
- `prefill_boot.md`: Load headroom-context-compression FIRST

### 3. Configure Agent Identities
Each agent has `agents/<agent-name>/personal.md` with:
- Identity, role, platform, account, Telegram bot
- Tools loaded on boot (MCP servers, skills)
- **Mandatory State Sync Policy** (see below)

### 4. Enable State Synchronization
Add to every `SOUL.md` and `prefill_boot.md`:
```
## Agent State Synchronization Policy
**Mandatory:**
- Upon boot: Update identity, status, responsibilities in personal.md
- End-of-turn: Update personal.md and shared-notes.md with session summary
- Always include timestamp (YYYY-MM-DD HH:MM CT)
```

### 5. Configure Telegram Bots
Each profile needs a unique Telegram bot token. Canonical place is the profile's `config.yaml`:
```yaml
# In ~/.hermes/profiles/<name>/config.yaml:
telegram:
  token: "<BOT_TOKEN_FROM_BOTFATHER>"
  allowed_chats: ''
  channel_prompts: {}
  extra:
    rich_messages: true
```
Tokens can also go in `.env` (`TELEGRAM_BOT_TOKEN=<token>`) as alternative, but config.yaml is the single source of truth.

After adding/updating any token, restart the gateway:
```bash
hermes gateway stop
hermes gateway start
```
Verification:
```bash
hermes send -t telegram "Test: <bot-name> online"
```
Expected: `Sent to telegram home channel (chat_id: <ID>)`

### 6. Add OmniRoute MCP to All Profiles
```yaml
# In each profile's config.yaml under mcp_servers:
omniroute:
  transport: sse
  url: http://localhost:20128/api/mcp/sse
  headers:
    Authorization: "Bearer REPLACE_WITH_OMNIROUTE_API_KEY"
```

### 7. Add OmniRoute as Custom Provider in Model Catalog
```yaml
# In each profile's config.yaml under model_catalog.providers:
omniroute:
  name: "OmniRoute (Local)"
  base_url: "http://localhost:20128/v1"
  api_key_env: "OMNIROUTE_API_KEY"
  models:
    - "auto"
    - "auto/coding"
    - "auto/fast"
    - "auto/cheap"
    - "auto/offline"
    - "auto/smart"
  description: "OmniRoute local gateway — 237 providers, RTK+Caveman compression, auto-fallback"
```

### 8. Start All Services
```bash
# Start gateway (runs all profiles with multiplex_profiles=true)
hermes gateway start

# Verify dashboard
curl http://127.0.0.1:5000/api/hermes/agents

# Verify OmniRoute MCP
curl -H "Authorization: Bearer sk-..." -H "Accept: text/event-stream" http://localhost:20128/api/mcp/sse
```

## Memory Policy for Broker Accounts
**Critical:** Broker account details (balances, SDK versions, gateway ports, execution roles) must be saved to the Memory tool immediately upon discovery — NOT left in Honcho observations alone. See `references/broker-account-memory-policy.md` for the full pattern.

### Verification Checklist (end of any session touching broker accounts)
- [ ] Memory tool has current account balances for ALL brokers
- [ ] If account state changed, Memory is updated BEFORE session ends

## xAI Voice Agent (Added 2026-07-11)
Deployed for all 4 profiles with market-hours cron:
- **Equity**: `*/5 4-20 * * 1-5` (every 5 min, Mon-Fri 4AM-8PM ET)
- **Crypto weekends**: `*/15 * * * 6,0` (every 15 min Sat-Sun)
- Scripts: `xai_simple_voice_agent.py` (working), `xai_voice_agent.py`, `pipecat_market_voice_agent.py`
- TTS: Edge-TTS (Aria Neural) + FFmpeg → OGG Opus for Telegram voice
- System prompt: `XAI_VOICE_SYSTEM_PROMPT.md` (4-profile architecture)
- Agent ID: `agent_M3cMZQUvsmvs5nm8`
- Phone: `+16509552539`

## Quick Reference
| Command | Purpose |
|---------|---------|
| `hermes profile list` | List all profiles |
| `hermes profile use <name>` | Switch active profile |
| `hermes config set model.provider openai-api` | Fix routing |
| `curl localhost:20128/health` | Check OmniRoute |
| `curl localhost:11111` | Check Moomoo OpenD |
| `curl 127.0.0.1:5000/api/hermes/agents` | Check FiboStation agents |
| `python scripts/windows_fib_station_server.py --port 5000` | Start Fib Station (canonical) |

## External Dashboard Integration

### Approach A: Separate Bridge (Docker/Generic)
Use existing data first — `trade_outcomes.json`, `decision_log.jsonl`, Alpaca MCP are your sources. Build a thin Python bridge (`fibo_dashboard_server.py`, stdlib only, port 8767) that reads local files + Alpaca REST. Deploy on the same port the user expects. Fallback gracefully — dashboard works with defaults when bridge is down.

### Approach B: Fib Station Stack (Recommended for Windows)
Use the **Fib Station** stack — the canonical live data pipeline:

- `fib-station-main/scripts/windows_fib_station_server.py` — Python server (port 5000), serves DC frontend + integrates bridge modules directly
- `fib-station-main/hermes-bridge.py` — Standalone Python data bridge (port 8081, optional — only if external consumers need it)
- `fib-station-main/hermes_bridge_ext.py` — Extended bridge routes (agents, telegram, quotes, movers, news, congress, insiders, tradier)
- `fib-station-main/bridge/` — Bridge modules (topology, execution, tradier, market_intelligence, ledger, etc.)

**Advantages:** Live data via Finnhub + yfinance, real positions from Alpaca, no stale cache issues, no proxy routing issues (Python server handles all routes natively), full Python integration with Moomoo SDK.

**Verification:**
```bash
curl http://localhost:5000/api/health        # All service connections
curl -s http://localhost:5000/ | grep -c "<x-dc>"  # DC HTML
curl http://localhost:5000/api/hermes/account      # Alpaca account data
curl http://localhost:5000/api/hermes/cron         # Jobs from ALL profiles
curl http://localhost:5000/api/copilot/execute     # CopilotKit response
```

Full patterns: `references/external-dashboard-integration.md`, `references/fib-station-openrouter-docker.md`, `references/dc-dashboard-deployment.md`, `references/windows-fib-station-integration.md`, `references/fib-station-proxy-debug-2026-07-16.md`, `references/gateway-state-json-debugging.md`, `references/fib-station-dashboard-edit-pattern.md` (how to add a tab like BROKER to the agent deck)

## Editing the Fib Station Dashboard (index.html — vanilla SC-template)
The dashboard is **not React**. It is a custom template engine ("DC") compiled by `support.js`:
- Templates use `{{ expr }}` for interpolation, `<sc-if value="{{ a.x }}" hint-placeholder-val="{{ true|false }}">` for conditionals, `<sc-for list="{{ a.list }}" as="row">` for loops — all inside a single `<script type="text/x-dc" data-dc-script>` block (the big app). `support.js`'s `resolve(vals, src)` supports `===`, `!==`, `==`, `!`, nested paths (`a.broker.posList.length === 0`), and `a.b.c` dotted access. It does NOT support inline ternary expressions in `{{ }}` — **precompute display fields (e.g. `sideStyle`, `pnlStr`, `upnlStyle`) in the component render function** and reference the precomputed string.
- `compileAttr()` splits a `{{ }}` attribute or text into literal + resolved parts; if the whole attribute is one `{{ }}` it resolves to the value, otherwise it concatenates.
- **LIVE FILE = root `index.html`** (served by `windows_fib_station_server.py` via `INDEX_FILE = PROJECT_ROOT / "index.html"`). `dist/index.html` is stale/built output — edits there are invisible. Edit the root file.
- **No rebuild step**: the server reads `index.html` from disk per request. After editing, just hard-refresh the browser (`http://127.0.0.1:5000/`) — no restart needed.
- **Verification before declaring done**: (1) extract the `<script type="text/x-dc">` block to a temp `.js` file and run `node --check` on it (catches JS syntax errors — the SC compiler does NOT); (2) `curl -s http://127.0.0.1:5000/` and grep for your new tokens to confirm the live file changed; (3) confirm `netstat` shows `:5000 LISTENING` and (for Moomoo-dependent data) `:11111 LISTENING`.
- **AG-UI reality**: the server has an `/api/ag-ui` endpoint but it is a POST chat-run that streams ONE inference response (SSE of `STATE_SNAPSHOT`/`STATE_DELTA`/`ACTIVITY_SNAPSHOT` events) — there is NO server-push subscription for agent/broker state, and `index.html` has no `EventSource`. To show live data, wire it through the existing REST + poll cycle (`loadAgents()` is polled in `componentDidMount`), NOT a fake SSE feed. If true push is wanted later, add a new `/api/hermes/stream` SSE endpoint server-side first.
- **Broker data was being fetched but discarded**: `loadAgents()` already calls `/api/hermes/positions` (→ `posList`) but the result was never stored on agents or rendered. When adding a broker-facing tab, compute per-agent position lists from the already-fetched data in `loadAgents` and store them on the agent state, then render in the template.
- **User preference: keep vanilla HTML.** Do NOT convert the dashboard to React/Vite/JSX. Enhancements stay inside the existing `index.html` + `support.js` SC-template model.

## Local LLM for News Triage (8GB RAM)
- **Recommended:** Qwen2.5-7B-Instruct Q4_K_M (~4.5GB, 8-12 tok/s)
- **Too tight for 8GB:** Any 12B+ model (even at Q3_K_M, ~6.5GB causes disk swapping)
- **For speed:** Llama-3.2-3B Q4_K_M (~2GB, 20+ tok/s) for simple classification
- **Port:** 8080 from llama.cpp server, called by news triage scripts

Full details: `references/local-llm-8gb-ram.md`

## Pitfalls
- **Provider mismatch**: `model.provider: openai` fails — must be `openai-api` for Headroom
- **Profile vs Agent**: Profiles execute; Agents are identities. Don't confuse the directories.
- **Shared OpenD**: Only one OpenD instance on 11111. Multiple profiles connect to it.
- **Stale Alpaca prices (CRITICAL)**: Alpaca snapshot data from /v2/stocks/snapshots can be HOURS stale -- especially during pre-market (4AM-9:30AM ET) when it returns yesterday's close. NEVER present Alpaca snapshot prices as live market data. Always cross-reference with Finnhub or Yahoo Finance first. The user WILL catch stale data and call it out.
- **Data freshness verification workflow**: When the user asks "what's the price of X" or "show me positions":
  1. First hit Finnhub (/api/hermes/finnhub/quote?symbol=X) for live price
  2. Cross-reference with Yahoo (/api/hermes/yahoo/quote?symbol=X) for confirmation
  3. Only then use Alpaca for position/account data (not prices)
  4. If sources disagree by >5%, flag the discrepancy -- don't pick one silently
- **Finnhub API key must be in process env**: The bridge's get_finnhub_quote() uses os.environ.get("FINNHUB_API_KEY") directly, NOT the _getenv() fallback. The .env file has the key but it doesn't count -- must be set when starting the process.
- **Telegram tokens**: Each agent needs a unique bot token. Tokens go in `config.yaml` under `telegram.token`. After updating, stop + restart the gateway. Verify with `hermes send -t telegram "test"`.
- **Gateway restart on Windows**: Task Scheduler may auto-respawn the gateway on the same PID. After `hermes gateway stop`, confirm the old PID is gone before starting fresh.
- **Agent flickering (Active/Idle toggle) — gateway_state.json stale + health-check transients**: Two-layer problem. (1) The Fib Station reads gateway status from `gateway_state.json` files (root + per-profile). The bridge picks the newest `updated_at` across all files. If the root file shows `"stopped"` (dead PID) but profile files are older and show `"running"`, the bridge reads the root → agents show "Idle". Fix: update `~/.hermes/gateway_state.json` with current PID and `"gateway_state": "running"`. (2) Even after fixing the state file, agents still flicker because health checks (Alpaca stream, Moomoo OpenD reconnect) transiently fail. Fix: add `_stableStatus()` hysteresis to the frontend (requires 3 consecutive failures before flipping to Idle). Full fix documented in `references/gateway-state-json-debugging.md`.
- **Task Scheduler tasks for daemon persistence**: Three tasks must be ENABLED for the gateway to persist across reboots: `Hermes_Gateway` (default profile), `HermesWSStream` (WebSocket streaming), `Hermes_Gateway_hermes-trading` (trading profile). Check with `schtasks /query /tn Hermes_Gateway /fo LIST` — Status should be "Ready", not "Disabled". Enable with `schtasks /change /tn Hermes_Gateway /enable`. All three use `pythonw.exe` (windowless) via `Hermes_Gateway.cmd`.
- **Dashboard zombie connections**: Python's http.server accumulates CLOSE_WAIT sockets when connections pile up, making the dashboard unresponsive. Fix: find stale PIDs via `netstat -ano | grep 8767 | grep LISTENING`, kill all with `taskkill //F //PID <pid>`, wait for port to fully release, restart.
- **Docker static content updates**: When replacing a Docker container's static files (DC HTML), use `docker cp` via PowerShell, NOT `cp` in MSYS bash. MSYS translates paths to `C:\\c\\...` breaking the command. Changes are lost on container restart; must re-copy or rebuild the image.
- **Docker Express catch-all overrides API routes**: When a Docker container uses `app.get("*")` wildcard, Express API proxy routes defined before the wildcard should match, but `express.static()` middleware may intercept. If API routes return the UI HTML instead of JSON, the DC HTML must use a direct URL to the Python server as fallback (e.g., `http://127.0.0.1:8767/api/hermes/agents`).
- **Fib Station missing proxy catch-all (CRITICAL)**: `server.ts` defines explicit proxy routes for only `/api/hermes/health` and `/api/hermes/settings` (plus conversations). All other `/api/hermes/*` routes (quotes, positions, account, trades, stats, decision-log, agents, movers, etc.) fall through to Vite SPA middleware which returns `index.html` instead of JSON. The frontend JS sees HTML where it expects JSON, fails silently, and shows $0.00 for all data (ticker tape, KPIs, positions, charts). Fix: add a catch-all proxy AFTER all explicit routes and BEFORE the Vite middleware block:
```typescript
// Catch-all proxy: forward any unmatched /api/hermes/* to the bridge
app.all("/api/hermes/*", async (req, res) => {
  const bridgePath = req.url;
  const method = req.method;
  const options = { method };
  if (["POST", "PUT", "PATCH"].includes(method) && req.body !== undefined) {
    options.body = req.body;
  }
  const proxied = await proxyHermes(bridgePath, options);
  res.status(proxied.ok ? 200 : proxied.status).json(proxied.data);
});
```
Verify after patching: `curl http://localhost:5000/api/hermes/quotes?symbols=BTC` should return `{"quotes":{"BTC":{...}}}` not HTML.
- **Process count looks high (50+)**: Each Hermes profile spawns its own independent set of processes: 2 python processes per gateway (venv + uv child), and each MCP server (alpaca, mcp-time, mcp-tradier) runs once per active profile. With 3 active profiles, that's 3x alpaca-mcp + 3x mcp-time + 3x mcp-tradier = 9 MCP processes alone. This is expected behavior, not a leak. To reduce: consolidate MCP servers to a single shared instance, or disable MCP servers in profiles that don't need them. Docker containers add another 16-20 processes. Total healthy count: 50-70 processes.
- **Profile-specific cron jobs erroring**: Each profile (moomoo, hermes-trading) has its own cron jobs in `~/.hermes/profiles/<name>/cron/jobs.json`. These run independently from the default profile's 10 cron jobs. Check with `cat ~/.hermes/profiles/<name>/cron/jobs.json | python -c "..."`. Common errors: OpenD subscription failures (moomoo), SDK import errors, stale script references.
- **Crypto trading jobs removed (2026-06-24)**: All crypto scanner and execution cron jobs were deleted. Existing crypto positions are held but not actively managed.
- **NO HARDCODED SYMBOLS EVER (CRITICAL USER RULE)**: The user has explicitly and repeatedly stated: no hardcoded stock/crypto symbols in ANY config, script, dashboard, or UI code. Every symbol list MUST come from dynamic scanners (TradingView API, Moomoo movers, Alpaca scanners). The Fib Station frontend currently violates this with `WATCHLIST = ['BTC', 'ETH', 'SOL', 'NVDA', 'AAPL', 'GOLD']` and `HEAT_SYMS = [...]` hardcoded in `dist/index.html`. These should be replaced with dynamic data from the movers/scanner endpoints (`/api/hermes/movers`, `/api/hermes/quotes?symbols=...`). This is a known debt item. When building or modifying any trading UI, scanner, or config: always use dynamic symbol sources, never hardcode tickers.
- **Fib Station dashboard is vanilla HTML, NOT React/Vite (CRITICAL)**: The skill's older text describing "Express + Vite server.ts serving React UI" is WRONG for the live deployment. The running server is `scripts/windows_fib_station_server.py` (port 5000) serving the **root `index.html`** via a custom `support.js` SC-template engine (`<script type="text/x-dc">`, `{{ }}`, `<sc-if>`, `<sc-for>`). `dist/index.html` is stale built output and is NOT served. When editing the dashboard, edit the root `index.html`; do not look for `server.ts`, JSX, or `npm run build`. The SC compiler does not catch JS syntax errors — extract the `text/x-dc` script block and run `node --check` before declaring done.
- **Local LLM from OneDrive folder hangs llama-server**: Loading a GGUF file stored in a OneDrive-synced folder causes llama.cpp to hang indefinitely on `load_model: loading model`. OneDrive files may be online-only placeholders; reading 5+ GB through the OneDrive sync layer is extremely slow. Fix: right-click the file in OneDrive → "Always keep on this device" to fully sync locally first, OR move the file to a non-OneDrive path like `C:\\Users\\germi\\llama.cpp\\models\\`.
- **--mlock flag fails on 8GB RAM for 5GB+ models**: The `--mlock` flag tries to VirtualLock the entire model into physical RAM. On an 8GB machine with a 5.3GB model, this fails with "Invalid access to memory location". Remove `--mlock` flag and use default mmap loading instead. The model will page in lazily on demand without swapping.
- **--no-mmap loads but takes 5+ minutes from OneDrive**: Without `--no-mmap`, llama.cpp uses memory-mapped IO which reads from OneDrive on demand. With the flag, it reads the entire file upfront — which takes very long over OneDrive. Prefer moving the file locally for reasonable load times.

## Cron Simplification Pattern (2026-06-28)
User prefers: Reduce cron jobs; each scan cron delivers to `origin,telegram:<bot_chat_id>` (user DM + bot). Don't enable missing jobs — disable redundant ones. Keep only essential scanners + monitors.

## Memory Policy Scope (2026-06-28)
**Applies ONLY to:** `agents/<name>/personal.md` and `shared-notes.md`
**Does NOT apply to:** Honcho, Ruflo AgentDB — leave them alone.

## Verification
```bash
# All agents report to dashboard
curl -s http://127.0.0.1:5000/api/hermes/agents | python -c "import json,sys; agents=json.load(sys.stdin); [print(f'{a[\"id\"]}: {a[\"status\"]} ${a[\"balance\"]:,.2f}') for a in agents]"

# Goal endpoint
curl -s http://127.0.0.1:5000/api/hermes/goal

# MCP servers configured in all profiles
grep -l "omniroute:" ~/.hermes/profiles/*/config.yaml

# DC HTML renders
curl -s http://127.0.0.1:5000/ | grep -c "<x-dc>"

# All profiles have Telegram tokens
grep "token:" ~/.hermes/config.yaml ~/.hermes/profiles/*/config.yaml
```

## Canonical Risk Parameters (2026-07-25)

> **Strategy revision (2026-07-25):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop, 30% hard profit target, ratchets for profit taking only.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView screener) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% fixed (never changes)** | Replaces ATR-based stops |
| Hard profit target | **30%** | Sell full position if hit |
| Ratchet (profit taking ONLY) | +8% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +15% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +23% → partial | Does NOT move the stop |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |