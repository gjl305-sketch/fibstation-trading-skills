# System Audit (Green-Check) Checklist

Reusable procedure for "make sure all servers are up / all systems green / all crons have skills" requests across the trading profiles. Run independent checks in parallel; report findings by area with evidence.

## 1. Infrastructure (parallel)
- **Ports**: `netstat -ano | grep LISTENING | grep -E ':(5000|8000|11111|9222|20128)\b'`
  - 5000 = Fib Station · 8000 = Honcho API · 11111 = Moomoo OpenD · 20128 = OmniRoute · 9222 = Chrome CDP
  - CopilotKit (4201/4401) is optional — only check if Docker CopilotKit containers are present
  - Dashboard v3 (8767) is DEAD — do NOT check or report it
- **Docker**: `docker ps -a --format "table {{.Names}}\t{{.Status}}"` — use `-a` to see exited containers too
  - OmniRoute: should be `healthy`
  - Honcho (germi-api-1, germi-deriver-1, germi-redis-1, germi-database-1): should all be `Up`
  - If containers are `Exited`: `docker start <name>` to restart them
  - If `germi-api-1` is MISSING (not just exited): recreate — see Section 7
  - If Docker itself is down: Docker Desktop.exe must be launched (service needs admin to start via sc)
- **Gateway procs**: `tasklist | grep -E "hermes|python"` (expect Hermes.exe + python.exe, not pythonw — pythonw is Fib Station)
- **Chrome CDP**: `curl -s -m 3 http://127.0.0.1:9222/json/version`
  - **Must include `--remote-allow-origins=*`** — Chrome 150+ rejects CDP WebSocket without it

## 2. MCP / Broker Health
- Moomoo: `mcp__moomoo__check_health` → expect `connected`
- CopilotKit: `mcp__copilotkit__copilotkit_health` (a single transient timeout is OK if the port is listening)
- Alpaca: `mcp__alpaca__get_account_info` → `status: ACTIVE`
- Ruflo: `mcp__ruflo__system_health` (ignore degraded memory/config — those are in-process artifacts), `mcp__ruflo__neural_status`, `mcp__ruflo__agentdb_health`

## 3. Cron Audit — DO NOT "fix" empty skills
Read each profile's `cron/jobs.json`. For every job:
- `enabled: true` + `state: scheduled` + `last_status: ok` = healthy.
- **`no_agent: true` jobs with `skills: []` are CORRECT.** They execute as plain scripts (`market-cycle.py`, `position-alert-cycle.py`). Assigning skills to a `no_agent` job breaks it. Only agent-type crons (no `no_agent` / `no_agent: false`) require a `skills` entry.
- Report `last_run_at` recency + `repeat.completed` count as liveness proof (hundreds–1000s of completions = firing).

## 4. Verify REAL trades (not just bots running)
Real trade records live in `scripts/trade_outcomes.json` per profile — NOT Ruflo AgentDB, and `decision_log.jsonl` may be MISSING. Count trades + latest `buy_time`. If crons run daily but the latest trade is >7 days old, bots may be stalled → verify the scanner still emits signals via a dry-run of the neural/scalper script.

## 5. "Ruflo neural trader" interpretation
`neural_status` with `models: 0, patterns: 0` is NORMAL here — there is no trained Ruflo model. The "neural" in `moomoo_neural_trader.py` is a local scorer (`query_neural` → `_local_score`), an A/B variant of `ross-scalper.py`. Treat Ruflo neural as a future capability, not a current trade engine. "Lumi bot" = Lumibot (Lumiwealth framework); present as `lumibot_strategy_base.py`.

## 6. Chrome CDP recovery (recurring "could not reach browser CDP")
If `9222` is down, relaunch headless. **Must use `terminal(background=true)`, not shell `&`** (the harness rejects `&` backgrounding in foreground mode):
```
"/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --remote-debugging-port=9222 --remote-allow-origins=* --user-data-dir="C:/Users/germi/AppData/Local/Temp/chrome-debug" --no-first-run --no-default-browser-check
```
**⚠️ `--remote-allow-origins=*` is mandatory** — Chrome 150+ rejects WebSocket connections from Hermes browser tool without it. Symptom: "Handshake status 403 Forbidden".
Verify: `curl -s -m 4 http://127.0.0.1:9222/json/version` → expect JSON with `"Browser": "Chrome/..."`

## 7. Docker Honcho container recovery (post-reboot)
After Docker Desktop restarts, Honcho containers may be `Exited` or MISSING:
1. Check: `docker ps -a --format "{{.Names}}\t{{.Status}}" | grep germi`
2. If `Exited`: `docker start germi-deriver-1 germi-redis-1 germi-database-1`
3. If `germi-api-1` MISSING (was removed, not just exited): recreate:
   ```
   docker run -d --name germi-api-1 --restart unless-stopped -p 8000:8000 -e AUTH_USE_AUTH=false --network honcho_default honcho-api:latest
   ```
4. Verify: `curl -s http://127.0.0.1:8000/health` → `{"status":"ok"}`
5. Check deriver logs: `docker logs germi-deriver-1 --tail 10`

## 8. Fib Station recovery
If port 5000 is down:
```
cd /c/Users/germi/OneDrive/Desktop/fib-station-main
/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/pythonw.exe scripts/windows_fib_station_server.py
```
Use `terminal(background=true)` for the launch. Verify: `curl -s http://127.0.0.1:5000/api/health` → `{"status":"ok","service":"fib-station-windows",...}`
Log: `C:\Users\germi\AppData\Local\fib-station\server.log`

## 9. Disk (avoid recursive `du` on the OneDrive/AppData tree — it times out at 60s)
- Free space: `df -h /c` or `wmic logicaldisk get size,freespace,caption`.
- NEVER run `du -sh ~/AppData/...` breadth-first — the tree is huge and hangs the 60s tool timeout. Use depth-1 or scoped paths only.

## Profile layout (2 active profiles — others deleted)
`~/AppData/Local/hermes/profiles/{default,hermes-trading}/cron/jobs.json`
Root profile has 10 paused crons (legacy from old6-profile architecture — expected, not a bug).
hermes-trading has 8 crons (5 enabled, 3 paused).
