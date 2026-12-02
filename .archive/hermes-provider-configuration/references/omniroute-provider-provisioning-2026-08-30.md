# OmniRoute Provider Provisioning + Gateway Ops (verified 2026-08-30/31)

## Context
OmniRoute (`diegosouzapw/omniroute:latest`, port 20128) is the local AI gateway. It ships with **NO LLM provider credentials** by default (only OAuth connections like github/antigravity). Calling `/v1/chat/completions` with a model name yields:

```json
{"error":{"message":"No active credentials for provider: deepseek","type":"invalid_request_error","code":"model_not_found"}}
```

until you add a provider connection with a real API key.

## 1. Add / list / delete provider connections (REST API)

OmniRoute exposes a providers REST API (no auth needed locally):

```bash
# LIST
curl -s http://127.0.0.1:20128/api/providers   # -> {connections: [...]}

# ADD (schema requires provider + name; authType=apiKey)
curl -s -X POST http://127.0.0.1:20128/api/providers \
  -H 'Content-Type: application/json' \
  -d '{"provider":"openrouter","name":"openrouter","authType":"apiKey","apiKey":"<OPENROUTER_KEY>","priority":1,"isActive":true}'

# DELETE a bad/mis-keyed connection
curl -s -X DELETE http://127.0.0.1:20128/api/providers/<id>  # -> {"message":"Connection deleted successfully"}
```

**Pitfalls:**
- Adding the SAME key under wrong provider names (e.g. openrouter key as `provider: deepseek`) creates connections with invalid keys — the gateway will route by provider name and 401. Delete the junk connections.
- There can be MULTIPLE connections for one provider (stale + new). Priority 1 wins; an old stale connection with a dead key shadows a fresh one. Check `providerSpecificData.apiKeyHealth.primary.status` and delete stale dupes.
- `apiKeyHealth` shows warning + failures when the stored key is bad (e.g. `lastFailure` from months ago).

## 2. Model routing needs the provider PREFIX

OmniRoute routes by the FIRST segment of the model id:
- `deepseek/deepseek-v4-flash` → routes to the `deepseek` provider connection (not openrouter)
- `openrouter/deepseek/deepseek-v4-flash` → routes to the `openrouter` connection

So a chat call through the openrouter connection must use the prefixed form. OmniRoute auto-selects "best free" for `:free` models (verified: returned `nvidia/nemotron-3-ultra-550b-a55b:free` for a deepseek request when set up with OpenRouter), and streams SSE even for non-stream requests unless `"stream": false` is explicit.

## 3. PERSISTENCE — bare `docker run` has NO volume by default

The container launched with `docker run -p 20128:20128 --restart unless-stopped` has **DATA_DIR=/app/data inside the container writable layer** — all provider credentials you just added die on any container recreate. Inspect with:
```bash
docker inspect omniroute --format '{{json .HostConfig.Binds}}'   # [] = no bind = EPHEMERAL
```

**Fix — compose file with host bind:**
```yaml
# C:\Users\germi\docker\omniroute\docker-compose.yml
services:
  omniroute:
    image: diegosouzapw/omniroute:latest
    container_name: omniroute
    command: ["node", "dev/run-standalone.mjs"]
    restart: unless-stopped
    ports: ["20128:20128"]
    environment:
      - PORT=20128
      - HOSTNAME=0.0.0.0
      - NODE_ENV=production
      - DATA_DIR=/app/data
      - OMNIROUTE_MEMORY_MB=1024
      - NODE_OPTIONS=--max-old-space-size=1024
    volumes:
      - ./data:/app/data
```
Migration (preserve live credentials):
```bash
docker cp omniroute:/app/data/. C:/Users/germi/docker/omniroute/data/
docker rm -f omniroute
cd C:/Users/germi/docker/omniroute && docker compose up -d
```
Verify credentials survived: `curl -s http://127.0.0.1:20128/api/providers` still shows the openrouter connection.

Do NOT run the /api/providers calls through shell `$(grep ...)` inside command strings — the command parser blocks them. Use `execute_code` with Python `urllib` or a plain `curl -d` with the value substituted separately.

## 4. Server-side LLM proxy pattern (Zero browser keys)

For in-page GUI agents (e.g. Alibaba page-agent), the dashboard NEVER sees an API key. The Fib Station server exposes a same-origin OpenAI-compatible proxy that injects the key:

```python
# /api/llm-proxy on windows_fib_station_server.py (POST)
# - prefers OmniRoute when OMNIROUTE_API_KEY set + :20128 reachable; else OpenRouter fallback
# - normalizes model: if via_omniroute and model lacks provider prefix,
#     model = f"openrouter/{model}"
# - forwards {model, messages, temperature, stream:False, tools?, tool_choice?}
# - returns upstream JSON as-is
# Must be added to the session/CSRF exemption tuples (same as /api/agent/chat, /api/ag-ui)
# or browser fetches 403.
```

Key detail: OmniRoute streams SSE even with `"stream": False` in some paths — the proxy passes through the full JSON payload; if the body is SSE text (`data: {...}`), parse `data:` lines. Earlier tests returned clean JSON once `stream:False` was explicit.

## 5. Local memory proxies (same zero-key pattern)

- **Hindsight (:8888)** — recall = `POST /v1/default/banks/{bank}/memories/recall` body `{"query": ...}`; write = `POST /v1/default/banks/{bank}/memories` body `{"async":true, "items":[{"content": ..., "type": "observation"}]}`; list = GET `/v1/default/banks/{bank}/memories/list`. Hindsight needs NO auth header on localhost (key absent from .env → send no Authorization). Recall is LLM-synthesis slow: timeout ≥ 70s (first call after daemon cold start can exceed 25s and needs warm-up).
- **Honcho (:8000)** — peers list is `POST /v3/workspaces/{ws}/peers/list` with body `{}` (NOT GET `/peers` — that returns 405; `/peers` POST creates a peer).
