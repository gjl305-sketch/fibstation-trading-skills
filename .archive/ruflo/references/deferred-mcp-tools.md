# Deferred MCP Tools — Diagnosis & Fix

**Date**: 2026-07-31
**Context**: 3+ repeated `Model generated invalid tool call: mcp__ruflo__*` errors across 3 model switches (mimo-v2.5, ling-3.0-flash, deepseek-v4-flash).

## Symptom

The assistant generates:
```
mcp__ruflo__hooks_intelligence_pattern_search(query="momentum scalping")
```
The runtime rejects it with:
```
Model generated invalid tool call: mcp__ruflo__hooks_intelligence_pattern_search
```

This happens for ANY `mcp__ruflo__*` tool called directly.

## Root Cause

Ruflo MCP tools are **deferred** — they live in the 339-tool deferred catalog listed in the system prompt. Deferred tools **cannot** be called as bare function calls. They must be invoked via the `tool_call` wrapper:

```
tool_call(name="mcp__ruflo__system_health", arguments={})
tool_call(name="mcp__ruflo__memory_search", arguments={"query": "...", "limit": 3})
tool_call(name="mcp__ruflo__hooks_intelligence_pattern_search", arguments={"query": "...", "topK": 3})
```

The MCP server runs in **stdio mode** (configured in `config.yaml` under `mcp_servers.ruflo`), not as an HTTP service. The gateway spawns the subprocess on demand for each tool call.

## Config (Verified Working)

From `config.yaml`:
```yaml
mcp_servers:
  ruflo:
    command: npx
    args:
      - -y
      - '@claude-flow/cli'
      - mcp
      - start
    enabled: true
```

## Model Behavior Across Providers

| Model | Provider | Behavior |
|-------|----------|----------|
| mimo-v2.5 | xiaomi | Generates bare calls, always fails |
| ling-3.0-flash | nous | Generates bare calls, always fails |
| deepseek-v4-flash | openrouter | Generates bare calls, always fails |

All three models exhibit the same behavior — the deferred tool pattern is a system constraint, not model-specific.

## Verification

Test the MCP server is alive and tools are registerable:
```json
{
  "name": "mcp__ruflo__system_health",
  "arguments": {}
}
// Returns: {"overall": "healthy", "score": 100}
```

## Repair Workflow (if MCP server is down)

1. Check config: `grep -A 5 "ruflo:" config.yaml` — must show `command: npx`, `enabled: true`
2. If gateway needs restart: `hermes gateway restart` (or wait for next session)
3. Run MCP server standalone: `npx -y '@claude-flow/cli' mcp start` (stdio mode, exits after handshake)
4. Verify: `tool_call(name="mcp__ruflo__system_health", arguments={})` must return `healthy`

## Failed Approaches

- Changing the config to use `ruflo@latest` instead of `@claude-flow/cli` — no change (same MCP tools)
- Running `npx -y '@claude-flow/cli' mcp start` in a background terminal — starts MCP server but tools remain deferred
- Swapping models (mimo → ling → deepseek) — all three exhibit the same issue
- The `tool_call` wrapper is the ONLY reliable invocation path
