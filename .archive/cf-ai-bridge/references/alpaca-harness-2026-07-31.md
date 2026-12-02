# Alpaca Think Harness — Session 2026-07-31

## Architecture

```
alpaca_harness.py (AlpacaThinkHarness) ──[HTTP POST /telemetry]──> CF Worker (relay, optional)
       │
       └──[OpenRouter chat/completions]──> deepseek/deepseek-v4-flash
```

## Files

| File | Purpose |
|------|---------|
| `bridge/streams/alpaca_harness.py` | Python harness client: collects telemetry, calls OpenRouter, routes decisions |
| `bridge/streams/moomoo_harness.py` | Same pattern for Moomoo (HTTP POST to CF Worker) |
| `cloudflare-harness/alpaca-agent/src/server.ts` | CF Worker: HTTP POST `/telemetry` endpoint, `@cf/zai-org/glm-4.7-flash` model |
| `cloudflare-harness/alpaca-agent/wrangler.jsonc` | DO binding: `SHARED_AGENT` → `MoomooThinkAgent` (moomoo-agent) |
| `scripts/windows_fib_station_server.py` | Fib Station server: harness startup, shutdown, status endpoints, manifest injection |
| `.env` | `LLM_MODEL=deepseek/deepseek-v4-flash`, `CF_ALPACA_HARNESS_WS_URL`, `CF_ALPACA_HARNESS_AUTH_TOKEN` |

## Key fixes applied

### 1. User-Agent header (HTTP 403 fix)
Cloudflare blocks Python's default `urllib` User-Agent. Added `User-Agent: Hermes-FibStation/1.0` to both `alpaca_harness.py` and `moomoo_harness.py`.

### 2. WebSocket → HTTP POST
Originally used WebSocket to `/agents/alpaca-agent/main`. Failed with HTTP 404 because `routeAgentRequest` can't route cross-service DO bindings. Switched to HTTP POST `/telemetry?token=...`.

### 3. _merged_env() called early
Harness `create_from_env()` reads `os.environ` for vars. `_merged_env()` must be called BEFORE harness initialization in `run()`.

### 4. Module-level globals
`alpaca_harness_client`, `moomoo_harness_client`, `_ALPACA_HARNESS_LOG_EVENTS` moved from `run()` locals to module-level so the route handler can access them.

### 5. Agent manifest injection
`_agent_manifest_payload()` now appends harness agents (`alpaca-harness`, `moomoo-harness`) to the agents list so they appear in the UI deck.

### 6. JSON-only system prompt
Strong prompt forcing JSON output. Temperature 0.2. Robust JSON extraction with brace matching for truncated responses.

## CF Worker config

- **URL**: `https://alpaca-think-harness.gjl305.workers.dev`
- **Model**: `@cf/zai-org/glm-4.7-flash`
- **DO binding**: `SHARED_AGENT` → `MoomooThinkAgent` (shared namespace, no migration needed)
- **Env vars**: `ENVIRONMENT=development`, `BROKER=alpaca_paper`

## CopilotKit

Built into Fib Station Python server at `/api/copilot/execute` and `/api/agent/chat`. Separate Node.js CopilotRuntime on port 3001 is redundant. `start-fib-station.ps1` updated to remove the CopilotRuntime launch section.