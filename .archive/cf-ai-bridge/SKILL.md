---
name: cf-ai-bridge
description: "Bridge Python AI to CF Workers with local LLM fallback."
tags: [cloudflare, workers, ai, reasoning, harness, deployment]
---

# Cloudflare AI Bridge (cf-ai-bridge)

Build harnesses that connect a Python trading system (Fib Station / Hermes) to a Cloudflare Worker for AI reasoning, with a local LLM fallback when the free-tier Worker can't handle the compute.

## Architecture

```
Python bridge client ──[HTTP POST /telemetry]──> CF Worker (relay, optional)
                           │
                           └──[OpenRouter API]──> Local LLM reasoning (fallback)
```

### Two modes

| Mode | Where reasoning runs | CF Worker role | When to use |
|------|---------------------|----------------|-------------|
| **Relay** | CF Worker (Workers AI) | AI reasoning + relay | Paid tier (30s CPU) |
| **Local** | Python via OpenRouter | Optional relay only | Free tier (10ms CPU limit) |

**Free-tier limitation**: CF Workers AI has a **10ms CPU time limit** per request. Complex AI reasoning with multi-field telemetry payloads will time out. Move reasoning to the Python client when on free tier.

## Harness client design

### HTTP POST (preferred) vs WebSocket

| Transport | Pattern | Works with |
|-----------|---------|------------|
| HTTP POST | `/telemetry?token=...` with JSON body | Any Worker |
| WebSocket | `wss://.../agents/<name>/<instance>` | Agents SDK + DO namespace |

**Avoid WebSocket with shared DO namespaces.** The `agents` SDK's `routeAgentRequest` function can't route WebSocket connections to cross-service DO bindings (HTTP 404/500). Always use HTTP POST when sharing a DO namespace between workers.

### Required: User-Agent header

**Cloudflare blocks Python's default `urllib` User-Agent (`Python-urllib/3.11`) with HTTP 403.** Always set an explicit User-Agent:

```python
req = urllib.request.Request(
    url, data=body, method="POST",
    headers={
        "Content-Type": "application/json",
        "User-Agent": "Hermes-FibStation/1.0",
    }
)
```

### Required: Load .env into os.environ

Harness `create_from_env()` functions read from `os.environ`. If the server loads `.env` separately, the harness won't see the vars. Ensure `_merged_env()` (or equivalent) is called **before** harness initialization:

```python
def run(...):
    _merged_env()  # inject .env into os.environ
    ...
    harness_client = create_from_env(...)
```

### JSON-only prompting for LLM reasoning

When calling OpenRouter/inference.sh from the harness client, use a strong system prompt to force JSON output:

```
"You are a JSON-only trading signal agent. You NEVER output prose or explanations. "
"You ALWAYS respond with a single JSON object and nothing else.\n\n"
...
"RESPOND WITH ONLY THIS JSON: "
'{"symbol": "...", "action": "buy"|"sell"|"hold", ...}'
```

Set `temperature: 0.2` for deterministic output, `max_tokens: 1024` to avoid truncation.

### Robust JSON extraction

Handle truncated responses, markdown fences, and prose wrappers:

```python
# Extract JSON from response — handle truncation and markdown fences
brace_start = json_str.find("{")
if brace_start >= 0:
    json_str = json_str[brace_start:]
    # Find matching closing brace
    depth = 0
    close_idx = -1
    for i, ch in enumerate(json_str):
        if ch == "{": depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0: close_idx = i; break
    if close_idx >= 0: json_str = json_str[:close_idx + 1]
```

## Diagnostic loop detector

The user said "your looping" twice this session. When you've repeated the same diagnostic cycle (restart → check → same error → restart → check → same error) **3+ times**, stop and summarize the state instead of retrying. A diagnostic loop wastes time and frustrates the user. Report what you know, what you don't know, and what you're hesitating on — the user can break the loop with one sentence.

## Pitfalls

- **Free-tier 10ms CPU limit**: AI reasoning with large telemetry payloads times out. Move reasoning to the Python client.
- **urllib User-Agent 403**: Cloudflare blocks Python's default `urllib` User-Agent. Always set a custom one.
- **WebSocket + shared DO namespace fails**: `routeAgentRequest` can't route cross-service DO bindings. Use HTTP POST.
- **Env vars not available**: `os.environ.get("MY_VAR")` returns empty if `.env` wasn't loaded before harness init. Call `_merged_env()` early.
- **JSON truncation**: Set `max_tokens: 1024` and use brace-matching extraction for truncated responses.
- **Model selection**: Some models (e.g., Nemotron) don't follow JSON-only instructions well. Use `deepseek/deepseek-v4-flash` or similar instruction-following models.

## Verification

```bash
# Test Worker health
curl -s https://<worker>.workers.dev/health

# Test telemetry push
curl -s "https://<worker>.workers.dev/telemetry?token=<secret>" \
  -X POST -H "Content-Type: application/json" \
  -H "User-Agent: Hermes-FibStation/1.0" \
  -d '{"account":{},"positions":[],"ts":"test"}'

# Check harness status
curl -s http://localhost:5000/api/hermes/alpaca-harness/status
```

## Related

- `cloudflare-agents` — Agents SDK, DO, WebSockets
- `workers-best-practices` — CF Workers code patterns
- `fib-station-dashboard` — Fib Station dashboard maintenance