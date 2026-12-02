# API Security Testing Checklist

Quick-reference for backend/API endpoint testing during dogfood QA.

## Endpoint Discovery

1. **From JS bundle**: `grep -oP '(?:fetch|axios)\s*\(\s*["`'"'"'`](.+?)["`'"'"'`]' bundle.js`
2. **From HTML source**: `curl -s https://example.com/ | grep -oP 'src="(/assets/[^"]+\.js)"'` then analyze each bundle
3. **From route config**: Check `wrangler.json`, `worker-configuration.d.ts`, server routes files if repo is accessible
4. **From OpenAPI/Swagger**: `/api/docs`, `/swagger.json`, `/openapi.json` if they exist

## Auth Testing Matrix

For each endpoint, test these variations:

```bash
# No auth (baseline — should fail for protected routes)
curl -s -w "\nHTTP %{http_code}" "https://example.com/api/endpoint"

# Fake Bearer token
curl -s -w "\nHTTP %{http_code}" -H "Authorization: Bearer fake-token" "https://example.com/api/endpoint"

# Fake API key header
curl -s -w "\nHTTP %{http_code}" -H "X-API-Key: fake-key" "https://example.com/api/endpoint"

# Cross-origin request
curl -s -w "\nHTTP %{http_code}" -H "Origin: https://evil.com" "https://example.com/api/endpoint"
```

## Severity Classification

| Finding | Severity | Example |
|---------|----------|---------|
| Financial data without auth | Critical | `/api/portfolio` returns equity, PnL |
| Chat/message history without auth | Critical | `/api/chat/export` returns conversations |
| Credentials/key metadata without auth | High | `/api/credentials/status` returns key prefix |
| Internal system state without auth | High | `/api/status` returns strategy, tools, config |
| Missing CSP or weak CSP | Medium | `unsafe-inline`, `unsafe-eval` in script-src |
| CORS misconfiguration | Medium | `Access-Control-Allow-Origin: *` on sensitive endpoints |
| Informational endpoint without auth | Low | `/api/health` returns uptime |

## Common Patterns in Cloudflare Workers

- Hono framework routes defined in `functions/api/route.ts`
- Durable Object state exposed via status endpoints
- Worker env bindings (secrets, KV, D1) checked via env object
- `wrangler.json` defines routes, bindings, and secrets
- Frontend calls `/api/*` prefix which maps to worker routes

## Report Format

For each API issue, include:
- Full endpoint URL
- HTTP method (GET/POST/etc.)
- Response body snippet (redact actual secrets, show structure)
- Whether auth was attempted and what happened
- curl command to reproduce
