# Chat Endpoint Hang — Missing `.env` Harness URLs (2026-08-06)

## Symptom
`POST /api/agent/chat` (or `/api/copilot/execute`) never returns. `curl` times out at
20-180s. Server keeps serving other routes (health, scanner-sync spam in logs).
Eventually the request shows in `netstat` as ESTABLISHED to port 5000 but no response.

## Root cause
`HermesProfileRuntime.chat()` spawns `hermes -z "DIRECT FIB STATION PROFILE TURN..." -t skills`
with a **180s subprocess timeout**. That subprocess loads the `hermes-trading` profile's MCP
config + tools. When the Cloudflare harness clients are `None` (because their env vars are
unset in `.env`), the broker streams can't initialize and the `hermes` subprocess blocks
waiting on broker/stream data → hits the 180s timeout → Fib Station returns nothing.

**The Workers were already deployed and live.** The user had said "bro they are already
deployed" — the failure was purely missing wiring in `.env`, NOT missing infrastructure.

## Diagnosis (do this BEFORE patching)
```bash
# 1. Are the CF Workers actually up? (they usually are)
curl -s https://moomoo-agent.gjl305.workers.dev/health
# → {"status":"ok","agent":"MoomooThinkAgent",...}
curl -s https://alpaca-think-harness.gjl305.workers.dev/health
# → {"status":"ok","agent":"AlpacaAgent","transport":"http-post",...}

# 2. Are the harness URLs in project-root .env?
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23
grep "HARNESS" .env
# → EMPTY = this is the bug. Workers are up, Fib Station just doesn't know their URLs.

# 3. Confirm the harness clients are None when env unset
python -c "from dotenv import load_dotenv; load_dotenv('.env')
from bridge.streams.moomoo_harness import create_from_env
print('moomoo harness:', create_from_env(get_account=lambda:{}))"   # → None if unset
```

## Fix
Add the harness URLs + auth tokens to project-root `.env`:
```
MOOMOO_HARNESS_URL=https://moomoo-agent.gjl305.workers.dev
CF_ALPACA_HARNESS_WS_URL=https://alpaca-think-harness.gjl305.workers.dev
MOOMOO_HARNESS_AUTH_TOKEN=<token>
CF_ALPACA_HARNESS_AUTH_TOKEN=<token>
```
**Do NOT set `CF_HARNESS_WS_URL`** — the moomoo-agent Worker is HTTP-POST (`/telemetry`),
not WebSocket. The `cloudflare_harness.py` WS client expects `wss://.../agents/<agent>/main`;
pointing it at the HTTP worker causes a handshake failure (the session did this, then reverted).

## Restart (required — env is read at startup)
```bash
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23
powershell -File scripts/start-fib-station.ps1 -NoBrowser
# or
python scripts/windows_fib_station_server.py
```
Kill any stale server on 5000 first (verify with `netstat -ano | findstr :5000`).

## Verify
```bash
curl -s "http://127.0.0.1:5000/api/health" | python -c "import sys,json; print(json.load(sys.stdin)['status'])"
# → ok

timeout 35 curl -s -X POST "http://127.0.0.1:5000/api/agent/chat" \
  -H "Content-Type: application/json" \
  -d '{"agentId":"hermes-trading","message":"what is my account equity?"}'
# → {"status":"completed","agentId":"hermes-trading","response":"...$7,640.79...","durationMs":~29000}

timeout 35 curl -s -X POST "http://127.0.0.1:5000/api/copilot/execute" \
  -H "Content-Type: application/json" \
  -d '{"agentId":"hermes-trading","instruction":"what is my account equity?"}'
# → {"action":"note","summary":"$7,611.03",...}
```

## Architecture clarification (user, 2026-08-06)
- `/api/agent/chat` → **main chat interface** (real Hermes profile `hermes-trading`, live broker data)
- `/api/copilot/execute` → **A2UI overlays only** (agent-to-UI components, NOT chat)
- Both route through `_load_profile_runtime().chat(hermes-trading)`. CopilotKit is NOT used for chat.
- `/api/copilot/execute` expects `instruction` or `message` in the POST body (NOT `prompt`) — sending `prompt` raises `ProfileRuntimeError: Chat message is required`.

## Secondary check
Moomoo OpenD on 11111 must be LISTENING (protobuf, not HTTP — verify with TCP connect, not curl).
If OpenD is down, the hermes-trading agent shows `partial`/`stream_offline` and chat may still
degrade. But the #1 hang cause in this session was the missing `.env` harness URLs.
