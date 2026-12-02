# CopilotKit A2UI Integration — Live Build (2026-07-26)

> **This is a LIVE implementation, not a plan.** The CopilotRuntime + A2UI
> panel is running on port 3001. See `copilot-runtime/` in the repo root.

## Architecture (Running)

```
Browser — FiboAgent Deck (port 5000, Python x-dc app)
  └─ FIBO·AI button → opens a2ui-bridge.html (draggable popup window)
                        └─ iframe → CopilotRuntime (port 3001, Node.js)
                                       ├─ BuiltInAgent (OpenRouter/DeepSeek V4 Flash)
                                       │  ├─ Tools: tradier_quotes, tradier_account, tradier_orders
                                       │  ├─ Tools: moomoo_account, moomoo_quote (proxy → port 5000)
                                       │  └─ MCP Apps: alpaca-mcp-server (uvx subprocess)
                                       ├─ A2UI middleware: a2uiEnabled=true
                                       └─ Static: a2ui/dist/ + a2ui-bridge.html
```

## Launch Script

Use `launch.sh` (not raw `node server.mjs`) — it sources credentials:

```bash
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23/copilot-runtime
bash launch.sh
```

The script exports Tradier sandbox and production tokens so they're available
to `defineTool` handlers without hardcoding in source. It also loads Alpaca
env vars from the hermes-trading profile `.env`.

## Tools: Tradier via defineTool (not MCP)

Tradier has NO local stdio MCP server — `@pipeworx/mcp-tradier` is gateway-only
(HTTP URL config, not a CLI command). Instead, use `defineTool` from
`@copilotkit/runtime/v2` to create direct REST tools on BuiltInAgent:

```js
import { defineTool } from "@copilotkit/runtime/v2";
import { z } from "zod";

const tradierQuotes = defineTool({
  name: "tradier_quotes",
  description: "Get real-time quotes for stock symbols...",
  parameters: z.object({
    symbols: z.string(),
    live: z.boolean().default(false),
  }),
  handler: async ({ symbols, live }) => {
    const token = live ? TRADIER_PROD_TOKEN : TRADIER_SANDBOX_TOKEN;
    const base = live ? "https://api.tradier.com/v1" : "https://sandbox.tradier.com/v1";
    const res = await fetch(`${base}/markets/quotes?symbols=${encodeURIComponent(symbols)}`, {
      headers: { "Authorization": `Bearer ${token}`, "Accept": "application/json" }
    });
    return { quotes: await res.json() };
  },
});
```

Credentials (set in launch.sh, never in source):
- Sandbox: `REPLACE_WITH_TRADIER_SANDBOX_TOKEN`, account `VA80592611`
- Production (realtime data only, no trading): `REPLACE_WITH_TRADIER_PROD_TOKEN`

Pass tools to BuiltInAgent via `config.tools` array. TypeScript types omit this
field but it's accepted at runtime (v1.63.2):

```js
const agent = new BuiltInAgent({
  model: "openai:deepseek/deepseek-v4-flash",
  config: {
    tools: [tradierQuotes, tradierAccount, tradierOrders],
  },
});
```

## Tools: Moomoo via Python Bridge Proxy

Moomoo uses OpenD's proprietary protobuf protocol (port 11111), not MCP.
Bridge via the Python server's REST endpoints on port 5000:

```js
const moomooAccount = defineTool({
  name: "moomoo_account",
  description: "Get Moomoo account status, positions, and balance",
  parameters: z.object({}),
  handler: async () => {
    const res = await fetch("http://127.0.0.1:5000/api/hermes/moomoo/account", {
      signal: AbortSignal.timeout(5000)
    });
    return { account: await res.json() };
  },
});
```

Available endpoints:
- `GET /api/hermes/moomoo/account` — account status and balance
- `GET /api/hermes/moomoo/quote?symbol=AAPL` — quote data

## Runtime Details

### Import Paths (Critical)

```js
// CORRECT
import { CopilotRuntime, createCopilotRuntimeHandler, BuiltInAgent, defineTool } from "@copilotkit/runtime/v2";
// WRONG — ERR_PACKAGE_PATH_NOT_EXPORTED
import { BuiltInAgent } from "@copilotkit/runtime/v2/built-in-agent";
```

Package: `@copilotkit/runtime@1.63.2`

### Model Routing — Use OpenRouter Directly

User corrected: "why through omni router and not open router." Set env BEFORE imports:

```js
process.env.OPENAI_BASE_URL = "https://openrouter.ai/api/v1";
process.env.OPENAI_API_KEY = process.env.OPENROUTER_API_KEY || "fallback";
process.env.COPILOTKIT_TELEMETRY_DISABLED = "true";
```

BuiltInAgent model: `"openai:deepseek/deepseek-v4-flash"`

Setting env after import has NO effect — captured at module load time.

### /info Discovery — Must Remap

CopilotKit React provider fetches `{runtimeUrl}/info`. Handler routes under
`basePath = "/api/copilotkit"`. Remap:

```js
const copilotPath = path === "/info" ? "/api/copilotkit/info" : path;
```

Without this: "Runtime info request failed with status 404".

### CORS

```js
res.setHeader("Access-Control-Allow-Origin", "*");
res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
res.setHeader("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Request-Id, x-api-key");
```

## A2UI Frontend

Built as Vite + React app in `copilot-runtime/a2ui/`.

### Component Catalog (10 components)

| Component | Description | Key Props |
|-----------|-------------|-----------|
| StockCard | Price, change%, signal badge | symbol, price, change_pct, signal |
| TradeAlert | ENTER/EXIT/ALERT with levels | symbol, action, entry, stop, target, confidence |
| PositionTable | Broker positions grid | positions[]: {symbol, qty, entry, current, pnl_pct, broker} |
| MarketOverview | SPY/VIX/gainer quad-grid | spy_change, vix, top_gainer, market_status |
| PerformanceChart | SVG sparkline | symbol, data[], change_pct |
| TradeLog | Recent closed trades | trades[], total_pnl, win_rate |
| ScannerResults | Ranked gainer list | title?, results[] |
| BrokerComparison | Side-by-side broker cards | brokers[]: {name, status, equity, cash, positions} |
| SignalPanel | RSI, MACD, volume, trend | symbol, price, rsi, macd, trend, support, resistance |
| AgentStatus | Agent health card | name, status, uptime, pnl, trades_today, broker, model |

### Build

```bash
cd copilot-runtime/a2ui
npm install --ignore-scripts   # avoid esbuild MSYS failures
npx vite build                 # ~90s
```

`node-fetch` warnings are harmless.

## A2UI Events from Python AG-UI Endpoint

Python server (`windows_fib_station_server.py`) emits A2UI surfaces after
every agent response via `_emit_a2ui_surfaces()` at line 1262:

```python
def _emit_a2ui_surfaces(self, thread_id, run_id, response, agent_id):
    # Stock symbols → StockCard components
    symbols = re.findall(r'\$([A-Z]{1,5})\b', response)
    if symbols:
        self._send_sse({"type": "createSurface", "surfaceId": "agent-analysis", ...})
        self._send_sse({"type": "updateComponents", "components": [{
            "type": "StockCard", "props": {"symbol": sym, "price": ..., "change_pct": ..., "signal": "watch"}
        }]})
    # Market queries → MarketOverview surface
    if any(w in resp_upper for w in ["MARKET", "SPY", "VIX"]):
        self._send_sse({"type": "createSurface", "surfaceId": "market-overview", ...})
        self._send_sse({"type": "updateComponents", "components": [{"type": "MarketOverview", "props": {...}}]})
    # Trade/portfolio queries → PositionTable with live Alpaca data
    if any(w in resp_upper for w in ["TRADE", "POSITION", "PORTFOLIO", "PNL"]):
        self._send_sse({"type": "createSurface", "surfaceId": "agent-trades", ...})
        self._send_sse({"type": "updateComponents", "components": [{"type": "PositionTable", "props": {...}}]})
```

A2UI protocol: `createSurface` declares a container, `updateComponents` fills
it. Both are standard AG-UI SSE events processed by the frontend's
`@ag-ui/client` A2UI message renderer.

## Dashboard Wiring

`toggleCopilot` (index.html ~line 4921) opens A2UI bridge alongside existing popup:

```js
toggleCopilot: () => {
  const next = !this.state.copilotOpen;
  this.setState({ copilotOpen: next });
  if (next) window.open('http://127.0.0.1:3001/a2ui-bridge.html',
    'A2UI', 'width=820,height=620,left=100,top=100,resizable=yes');
},
```

## Pitfalls

- `@copilotkit/runtime/v2/built-in-agent` does NOT exist
- OmniRoute is wrong for CopilotRuntime — use OpenRouter directly
- `/info` must remap to `/api/copilotkit/info`
- `config.tools` accepted at runtime but missing from TypeScript types (v1.63.2)
- Moomoo has no stdio MCP server — use Python bridge proxy
- `@pipeworx/mcp-tradier` is gateway-only (HTTP URL), not local stdio
- `Bearer` token header: always use quoted key `"Authorization"`, not shorthand
- Existing dashboard AG-UI is compatible — same event types
