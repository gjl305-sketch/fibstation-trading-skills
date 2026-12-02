# Cloudflare Harness Local Reasoning — 2026-07-31

## Problem
CF Workers AI free tier has a 10ms CPU time limit per request. The model `@cf/zai-org/glm-4.7-flash` cannot complete AI reasoning within this budget. All harness telemetry pushes timed out.

## Solution
Move AI reasoning from the CF Worker to the Python bridge client, which calls **OpenRouter** directly. The CF Worker becomes an optional relay.

## Key Files Changed
- `bridge/streams/alpaca_harness.py` — rewritten: `AlpacaThinkHarness` class, OpenRouter `/v1/chat/completions` for reasoning, temperature=0.2, model=deepseek/deepseek-v4-flash, max_tokens=1024
- `scripts/windows_fib_station_server.py` — module-level globals, agent manifest injection, status endpoints
- `.env` — `LLM_MODEL=deepseek/deepseek-v4-flash`

## Pitfalls
- CF Workers AI free tier = 10ms CPU — insufficient for any reasoning. Do NOT use for signal generation.
- Python urllib default User-Agent blocked by Cloudflare → always set `User-Agent: Hermes-FibStation/1.0`
- `routeAgentRequest` cannot route to cross-service DO bindings → use HTTP POST, not WebSocket
- Harness clients must be module-level globals, not local to `run()`
- Agent manifest injection required for UI visibility