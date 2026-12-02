# CopilotKit / A2UI + Real Agent Routing in Fib Station (2026-08-06)

## Goal
Eliminate external CopilotRuntime process on port 3001. Serve A2UI and route all chat/execute through the main Fib Station Python server on 5000, ensuring every response comes from real Hermes profiles (hermes-trading, default) or Cloudflare harness agents — never direct generic OpenRouter or mocks.

## Key Changes
- `windows_fib_station_server.py`:
  - Added `_copilot_execute_via_profile(instruction, context)` that calls `_load_profile_runtime().chat(agentName or "default", ...)` 
  - `/api/copilot/execute` now delegates to it (instead of `_openrouter_generate`).
  - Added subprocess management for optional Node runtime + static serving of `copilot-runtime/a2ui/dist` at `/a2ui/`.
  - `_serve_a2ui_static` and patched `do_GET` for A2UI paths.
- `start-fib-station.ps1`:
  - Removed all references to launching separate `copilot-runtime` / port 3001.
  - Header and final banner updated to "CopilotKit: built-in at /api/copilot/execute" and "real Hermes + Cloudflare agents".
  - Only launches the unified Python server.

## Verification Pattern (run after changes)
```bash
# 1. Hermes-trading real data
curl -s -X POST http://127.0.0.1:5000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"agentId":"hermes-trading","message":"What is the current status of my Alpaca hermes-trading account? List any open positions and recent fills.","history":[]}' \
  | python -c 'import sys,json; d=json.load(sys.stdin); print(d.get("runtimeProfileId")); print(d.get("response")[:600])'

# Expect: runtimeProfileId == "hermes-trading", response contains real equity, QNME position, fills.

# 2. Moomoo / CF path
curl -s -X POST http://127.0.0.1:5000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"agentId":"moomoo","message":"Get my current Moomoo account status and any positions.","history":[]}' 

# Expect: real Moomoo SIMULATE data (e.g. account 2366537, total assets, QNME position).

# 3. Confirm no 3001
netstat -ano | findstr ":3001" || echo "no 3001 listener (good)"
grep -i "copilot-runtime\|3001" scripts/start-fib-station.ps1 || echo "launcher clean"
```

## Pitfalls Avoided
- Do not leave launch scripts that start separate Node on 3001 — it creates the "external port" the architecture explicitly rejects.
- Always test with explicit `agentId` ("hermes-trading", "moomoo", "default") and inspect for broker data in the response. Generic LLM responses without account numbers = routing failure.
- A2UI static must be served from the Python process; the Node runtime is optional/deprecated for full surfaces.

## Related
See main SKILL.md sections on "CopilotKit Integration Points", "MCP Tools Consolidation", and "Launch script update". Update this reference when the embedding pattern changes.

## References from session
- Patched routing in windows_fib_station_server.py (lines ~2327-2339 for execute, added _copilot_execute_via_profile).
- Verified live broker data in responses (QNME 9600sh, equity figures, fills).
- ps1 cleaned of all external runtime launch logic.