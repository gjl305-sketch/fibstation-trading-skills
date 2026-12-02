# Native CopilotRuntime + A2UI Embedding in Fib Station (2026-08)

**Class**: Unify CopilotKit / A2UI runtimes inside the main Fib Station Python server (port 5000) instead of separate external processes/ports. Ensures all chats route to real Hermes profiles + Cloudflare harness agents.

## Core Rule (user directive)
"Copilot kit must live inside the fib server, not externally."

- Eliminate port 3001 Node process.
- Serve A2UI static directly from `windows_fib_station_server.py`.
- Route `/api/copilot/execute` (and agent chat) through `_load_profile_runtime().chat()` so responses come from real agents (default overseer, hermes-trading, harnesses) not raw OpenRouter.
- Do **not** introduce Docker for "external port" concerns — Fib Station is native Windows by design.

## Implementation Patterns

### 1. Reroute Copilot Execute to Real Profile Runtime
Replace direct `_openrouter_generate` in the execute handler:

```python
def _copilot_execute_via_profile(instruction: str, context: dict | None = None, json_mode: bool = False) -> dict:
    runtime = _load_profile_runtime()
    agent_name = (context or {}).get("agentName", "default")
    history = (context or {}).get("history", [])
    result = runtime.chat(agent_name, instruction, history=history, broker_context=None)
    response = result.get("response", "")
    if json_mode:
        try: return json.loads(response)
        except: return {"action": "note", "summary": response, "details": {}}
    return {"action": "note", "summary": response, "details": {}}

# In do_POST for /api/copilot/execute:
result = _copilot_execute_via_profile(instruction, context, json_mode=True)
self._send_json(result)
```

Legacy `_openrouter_generate` kept only for backward compat; mark as DEPRECATED.

### 2. Serve A2UI Static from Python (no separate runtime needed for frontend)
Patch `do_GET`:

```python
def _serve_a2ui_static(self, path: str) -> bool:
    a2ui_dist = PROJECT_ROOT / "copilot-runtime" / "a2ui" / "dist"
    # normalize, security check, mime map, read + send with Cache-Control
    ...

# In do_GET, before generic static:
if path.startswith("/a2ui/") or path == "/a2ui-bridge.html":
    if _serve_a2ui_static(self, path): return
```

Update health to report copilotkit intelligence on port 5000.

### 3. Optional Subprocess Embed for Full CopilotRuntime (if BuiltInAgent surfaces required)
```python
_COPILOT_RUNTIME_PROC = None

def _start_copilot_runtime() -> bool:
    runtime_dir = PROJECT_ROOT / "copilot-runtime"
    env = _merged_env()
    node_env = os.environ.copy(); node_env.update(env)
    node_env["OPENAI_BASE_URL"] = "https://openrouter.ai/api/v1"
    node_env["OPENAI_API_KEY"] = env.get("OPENROUTER_API_KEY", "")
    node_env["COPILOTKIT_TELEMETRY_DISABLED"] = "true"

    proc = subprocess.Popen(["node", "server.mjs"], cwd=runtime_dir, env=node_env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    # drain threads for stdout/stderr
    # poll socket 127.0.0.1:3001 up to 30s
    ...

def _stop_copilot_runtime(): ...
```

Call in `run()` after Ruflo. Call `_stop...` in finally.

**Note (session 2026-08)**: This path often fails on Windows if `npm install` never run in copilot-runtime/ (missing @copilotkit/runtime). Static + profile routing is sufficient for most cases.

### 4. Verification
- `curl http://127.0.0.1:5000/a2ui/` → serves index.html
- `curl -X POST http://127.0.0.1:5000/api/copilot/execute ...` → response from real profile runtime (mentions Hermes agents, Honcho, no direct LLM wrapper)
- `/api/health` → copilotkit block shows port 5000, intelligence_open: true
- Agent manifests include real profiles + harnesses
- No listener on 3001 (or optional)

### Anti-Patterns / Decisions
- **Do not Dockerize** for "it hits an external port". Unification goal is single native process on 5000. Docker re-introduces separation + Windows friction.
- Never leave chat paths on raw `_openrouter_generate` or mocks when real profile runtime + harnesses are available.
- Deprecate `copilot-runtime/server.mjs` launch in `start-fib-station.ps1` once static + routing is solid.
- Update references/copilotkit-agui-integration.md (old external 3001 docs) when architecture changes.

## Related Files Changed in Session
- scripts/windows_fib_station_server.py: added _copilot_execute_via_profile, _start/stop_copilot_runtime, _serve_a2ui_static, patches to do_GET + execute handler.
- Health and routes updated to reflect built-in status.

This pattern keeps the entire gateway (profiles, harnesses, A2UI, broker streams) inside one process for the multi-agent Fib Station.
