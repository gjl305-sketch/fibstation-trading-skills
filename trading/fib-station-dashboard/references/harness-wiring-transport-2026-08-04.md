# Fib Station Cloudflare Harness Wiring & Transport Matching (2026-08-04)

Session detail for `fib-station-dashboard` §"Harness Wiring & Transport Matching (2026-08-04)".
User requested: "set the two harnesses, moomoo should have been up, and tradier should now be the alpaca2nd account agent harness".

## The two live workers (both HTTP POST `/telemetry`, both verified reachable)

| Worker | `/health` response | Transport |
|---|---|---|
| `https://moomoo-agent.gjl305.workers.dev` | `{"agent":"MoomooThinkAgent"}` | http-post |
| `https://alpaca-think-harness.gjl305.workers.dev` | `{"agent":"AlpacaAgent","model":"@cf/zai-org/glm-4.7-flash","transport":"http-post","account":"alpaca_paper"}` | http-post |

## Golden rule: WebSocket client ≠ HTTP worker

- `bridge/streams/cloudflare_harness.py` (`CloudflareHarnessClient`, gated by `CF_HARNESS_WS_URL`)
  is a **WebSocket** client (expects `wss://…/agents/tradier-agent/main`, reads frames `{type:"decision"}`).
- The alpaca + moomoo workers are **HTTP POST** workers (serve `/telemetry` + `/health`, no WS upgrade route).
- A WS client pointed at an HTTP worker does the handshake, fails the upgrade, parks after
  `max_reconnect_attempts` (default 2) and logs `cloudflare_harness_parked`. No orders.

**Resolution:** HTTP workers get HTTP clients.
- Moomoo → `moomoo_harness.py` `MoomooHarnessClient` (HTTP POST `/telemetry` push of OpenD data).
- Alpaca-2nd account → `alpaca_harness.py` `AlpacaThinkHarness` (local OpenRouter reasoning via
  `OPENROUTER_API_KEY`, optional HTTP relay to worker via `CF_ALPACA_HARNESS_WS_URL` = `relay_url`).
- `CF_HARNESS_WS_URL` (the tradier WS client) stays **unset** — no CF WebSocket needed per user architecture.

## User's architecture statement (verbatim intent)

"the agent harness lives in the fibstation server and alpaca ws pings the server ... we need a
websocket helper to direct pings to the cf agent, agent wakes up and streams reply, analysis,
decisions and the hermes default agent oversees for errors/failures in that workflow. the 2 local
hermes agent profile and cf agent just need the inference from the provider so no cf ws needed.
just ws from data sources and brokers"

→ Inference: local Hermes profiles (`default` overseer + `hermes-trading`) + CF agents call the
provider (OpenRouter / Workers AI). WS is reserved for data/broker feeds only. `default` overseer
thread (`DaemonSupervisor` / `OverseerOrchestrator`) is the error-watcher for the workflow.

## Where the env vars actually live (the gotcha)

The harness vars are in the **project root `.env`**:
`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\.env`

This is the file `_merged_env()` reads (`PROJECT_ROOT/.env` + `HERMES_ROOT/.env`), merging into
`os.environ` with **direct assignment** (`merged[key]=value`, not `setdefault` — setdefault skips
keys already inherited from the parent process).

**Do NOT check the Hermes profile `.env` files** (`AppData/Local/hermes/.env`,
`profiles/hermes-trading/.env`) for these harness vars — they are not there, and a check against
them falsely reports "unset". Confirm against the project root `.env`.

Relevant keys in project `.env` (values trimmed of `\r`):
```
MOOMOO_HARNESS_URL = https://moomoo-agent.gjl305.workers.dev
MOOMOO_HARNESS_AUTH_TOKEN = <20 chars>
CF_ALPACA_HARNESS_WS_URL = https://alpaca-think-harness.gjl305.workers.dev
CF_ALPACA_HARNESS_AUTH_TOKEN = <27 chars>
```

## create_from_env gates

| Client | Gates on | If set → runs | If unset → None |
|---|---|---|---|
| `moomoo_harness.create_from_env` | `MOOMOO_HARNESS_URL` | HTTP push loop (`/telemetry`) | no-op |
| `alpaca_harness.create_from_env` | `OPENROUTER_API_KEY` | local OpenRouter reasoning; `relay_url` from `CF_ALPACA_HARNESS_WS_URL` optional | no-op |
| `cloudflare_harness.create_from_env` | `CF_HARNESS_WS_URL` (WS) | WS client | no-op (leave unset) |

`AlpacaThinkHarness` model defaults to `LLM_MODEL` (else `deepseek/deepseek-v4-flash`), temp 0.2.

## End-to-end verification (done 2026-08-04)

Both workers accepted real telemetry POSTs with their `.env` tokens:
```
POST https://moomoo-agent.../telemetry?token=...  → {"ok":true,"receivedAt":"..."}
POST https://alpaca-think-harness.../telemetry?token=... → {"ok":true,"decision":{"action":"hold","symbol":"MARKET","confidence":0,"rationale":"No signal"}}
```

`python` import test with project `.env` loaded into `os.environ` confirmed both
`create_from_env` return real clients (not None):
- `MoomooHarnessClient` base_url = moomoo-agent worker ✅
- `AlpacaThinkHarness` relay_url = alpaca-think-harness worker, model deepseek-v4-flash ✅

## Server restart to load harness threads

A long-running Fib Station predates the `.env`, so harnesses no-op. Restart via canonical launcher:
```bash
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/start-fib-station.ps1 -NoBrowser
# or: cmd //c go.bat
```
Note: `taskkill /PID <uv-child> /F` kills the uv-python child but the `pythonw` parent (a `cmd`
host) may refuse ("operation not supported"). Just relaunch through the launcher — port bind check
makes dup unsafe. Confirm new chain (e.g. pythonw 5720 → uv python 15508), then health:
`curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5000/api/health` → 200.

Log lines that confirm harnesses started — `C:\Users\germi\AppData\Local\fib-station\server.err.log`:
```
[moomoo-harness] client starting (MOOMOO_HARNESS_URL configured)
[alpaca-harness] client starting (CF_ALPACA_HARNESS_WS_URL configured)
[alpaca-harness] alpaca_harness_connected: {'model': 'deepseek/deepseek-v4-flash'}
```
`/api/diagnostics/agents` then shows `alpaca:market` state live etc.

## Caveats / follow-ups

- Moomoo OpenD (11111) can show a port LISTENING yet refuse connections (WSAECONNREFUSED) — the
  moomoo harness will park (bounded retries) until OpenD is re-logged via the desktop app. OpenD
  uses a proprietary protobuf protocol, not HTTP — don't `curl` it.
- The `alpaca-agent/src/server.ts` and `alpaca_harness.py::STRATEGY_SYSTEM` still encoded the
  RETIRED strategy (maxPositions 3, takeProfit 30%, scaleOut 8/15/23) as of this session — flag if
  the CF harness ever fires a decision that must match the current 10%-trail / no-target / max-5 rules.
