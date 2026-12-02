# Tradier API + CopilotKit defineTool Pattern

## Context

Built 2026-07-26 while integrating CopilotKit's CopilotRuntime (v1.63.2) with
the Fib Station trading dashboard. Tradier has no stdio MCP server — the
`@pipeworx/mcp-tradier` npm package is a gateway URL only
(`url: "https://gateway.pipeworx.io/tradier/mcp"`), not a local subprocess.

## Solution: defineTool on BuiltInAgent

Use `defineTool` from `@copilotkit/runtime/v2` to add REST-based tools directly
to the BuiltInAgent. The handler makes HTTP calls with credentials embedded.

```javascript
import { defineTool } from "@copilotkit/runtime/v2";
import { z } from "zod";

const tradierQuotes = defineTool({
  name: "tradier_quotes",
  description: "Get real-time quotes for stock symbols via Tradier API.",
  parameters: z.object({
    symbols: z.string().describe("Comma-separated symbols, e.g. 'AAPL,TSLA'"),
    live: z.boolean().default(false).describe("Use production (live) data"),
  }),
  handler: async ({ symbols, live }) => {
    const token = live ? TRADIER_PROD_TOKEN : TRADIER_SANDBOX_TOKEN;
    const base = live ? "https://api.tradier.com/v1" : "https://sandbox.tradier.com/v1";
    const res = await fetch(`${base}/markets/quotes?symbols=${encodeURIComponent(symbols)}`, {
      headers: { Authorization: `Bearer ${token}`, Accept: "application/json" }
    });
    return { quotes: await res.json() };
  },
});

// Pass tools in config.tools (TypeScript types omit this field but runtime accepts it)
const agent = new BuiltInAgent({
  model: "openai:deepseek/deepseek-v4-flash",
  config: { tools: [tradierQuotes, tradierAccount, tradierOrders] },
});
```

## Tradier Credentials (2026-07-26)

| Env Var | Value | Purpose |
|---------|-------|---------|
| `TRADIER_SANDBOX_TOKEN` | `REPLACE_WITH_TRADIER_SANDBOX_TOKEN` | Sandbox API — trading + delayed data |
| `TRADIER_ACCOUNT_ID` | `VA80592611` | Account identifier |
| `TRADIER_PROD_TOKEN` | `REPLACE_WITH_TRADIER_PROD_TOKEN` | Production — real-time market data only (no trading) |

## Launch Pattern

Use a bash wrapper to export creds before starting Node (keeps keys out of .mjs):

```bash
export TRADIER_SANDBOX_TOKEN="..."
export TRADIER_ACCOUNT_ID="..."
export TRADIER_PROD_TOKEN="..."
exec node server.mjs
```

## MCP Server Availability

| Broker | MCP Server | Type | Works in CopilotRuntime? |
|--------|-----------|------|--------------------------|
| Alpaca | `uvx alpaca-mcp-server` | stdio | ✅ Yes |
| Tradier | `@pipeworx/mcp-tradier` | gateway URL | ❌ No (not stdio) |
| Moomoo | `moomoo-api-mcp` | SDK wrapper (OpenD) | ❌ No (proprietary protocol) |

For Tradier and Moomoo, use `defineTool` + direct REST API calls, or proxy
through the existing Python `/api/hermes/*` bridge endpoints.
