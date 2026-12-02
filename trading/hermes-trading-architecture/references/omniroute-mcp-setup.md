# OmniRoute MCP Server Setup

## Overview
OmniRoute provides an MCP server with 37 tools across 13 scopes, exposed via SSE transport on `http://localhost:20128/api/mcp/sse`.

## Enable MCP Server
1. Open OmniRoute dashboard: `http://localhost:20128`
2. Login with password: `Mi@mi1987`
3. Navigate to **Endpoints** (sidebar) → **MCP Server** → **Enable**

## MCP Configuration for Hermes
Add to each profile's `config.yaml` under `mcp_servers`:

```yaml
omniroute:
  transport: sse
  url: http://localhost:20128/api/mcp/sse
  headers:
    Authorization: "Bearer REPLACE_WITH_OMNIROUTE_API_KEY"
```

## Available Tool Scopes (13)
- **Provider Management** — add/remove/configure AI providers
- **Model Routing** — auto/fast/coding/reasoning/vision model selection
- **Compression Engines** — Caveman, RTK, Headroom, CCR, LLMLingua, Aggressive, Ultra
- **Quota Management** — track provider usage limits
- **Quota Sharing** — share provider quotas across API keys
- **API Keys** — create/revoke/list keys
- **Endpoints** — manage custom endpoints
- **Combos** — group providers for failover
- **Combo Studio** — live routing cascade
- **Provider Quota** — track usage limits
- **Embedded Services** — manage local proxy services
- **Discovery** — scan providers for free access
- **Engine Combos** — combine compression engines

## Verification
```bash
# Test SSE connection (requires Bearer auth + Accept: text/event-stream)
curl -H "Authorization: Bearer REPLACE_WITH_OMNIROUTE_API_KEY" \
     -H "Accept: text/event-stream" \
     http://localhost:20128/api/mcp/sse

# Expected: JSON-RPC initialization sequence (errors like "Server not initialized" or "Bad Request: Server not initialized" mean the server is running and waiting for client handshake)
```

## Models API (No Auth Required for List)
```bash
curl http://localhost:20128/api/v1/models
# Returns 200+ models from 100+ providers
```

## Troubleshooting
| Issue | Fix |
|-------|-----|
| "MCP server is disabled" | Enable in Dashboard → Endpoints → MCP Server |
| "Authentication required" | Include `Authorization: Bearer <key>` header |
| "Not Acceptable: Client must accept text/event-stream" | Add `Accept: text/event-stream` header |
| "Bad Request: Server not initialized" | This is normal — server is waiting for MCP initialize handshake |
| Connection refused | Docker container not running: `docker start omniroute` |