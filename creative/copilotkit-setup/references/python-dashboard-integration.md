# CopilotKit + Python HTTP Dashboard Integration

When your frontend is a Python HTTPServer serving a static HTML file (not React),
you can still integrate CopilotKit by using a sidecar Vite + React app and a
sidebar link with AG-UI endpoints.

## Architecture

```
Browser
  ├── Python dashboard (port 8767/8769) → HTML + JS + SSE
  └── CopilotKit chat (port 8768)       → Vite + React + CopilotKit
        ↓
  CopilotKit Intelligence (port 4201)   → Docker (LLM backend)
```

## Setup

### 1. Sidecar chat app

Create a standalone Vite + React + TypeScript project next to the dashboard:

```bash
mkdir copilotkit-chat && cd copilotkit-chat
npm install @copilotkit/react-core vite @vitejs/plugin-react react react-dom
```

Key imports:

```tsx
import { CopilotKit, CopilotSidebar } from "@copilotkit/react-core/v2";
import "@copilotkit/react-core/v2/styles.css";

<CopilotKit runtimeUrl="http://localhost:4201" useSingleEndpoint>
  <CopilotSidebar defaultOpen />
</CopilotKit>
```

Run on a different port: `npx vite --port 8768`

### 2. Dashboard sidebar link

Add a link in the dashboard's sidebar that opens the chat in a new tab:

```html
<a href="http://localhost:8768" target="_blank" class="nav-item"
   style="color:var(--accent);background:var(--accent-bg);border-radius:8px;">
  🤖 AI Chat
</a>
```

### 3. AG-UI info endpoint (optional)

The Python dashboard server can expose an AG-UI-compatible info endpoint
that the CopilotKit agent can query via its frontend tools:

```python
def do_GET(self):
    if self.path == "/api/agui/info":
        self._json({
            "type": "state_snapshot",
            "agents": {"scanner": "online", "daemon": "running"},
            "portfolios": ["alpaca", "moomoo-paper", "moomoo-live"],
        })
```

This lets the CopilotKit agent read live dashboard state without needing
a React frontend to proxy it.

### 4. Multiple backend scenario

Three parallel services:
- **Old dashboard** (port 8767) — the original Python server
- **New dashboard** (port 8769) — enhanced version with AG-UI endpoints
- **CopilotKit chat** (port 8768) — Vite dev server with CopilotSidebar
- **Intelligence** (port 4201) — CopilotKit Intelligence Docker backend

Each is independently addressable. The AG-UI protocol between them is SSE-based.

## AI Chat → Dashboard data flow

1. User opens CopilotKit sidebar on port 8768
2. User asks a question about portfolio/positions
3. Agent calls a server-side tool that reads from dashboard's `/api/portfolios`
4. Result streams back via AG-UI SSE events

For this to work, register the tool on the CopilotKit runtime server side
(not in the Python server — in the Hono/Express runtime that proxies
to Intelligence):

```ts
// Add custom server-side tool to CopilotKit runtime
runtime.registerTool({
  name: "getPortfolio",
  description: "Read current Alpaca portfolio",
  handler: async () => {
    const res = await fetch("http://localhost:8769/api/live");
    return res.json();
  },
});
```

## Key port conventions

| Service | Port | Purpose |
|---------|------|---------|
| Old dashboard | 8767 | Original Python HTTPServer |
| New dashboard | 8769 | Enhanced dashboard with AG-UI |
| CopilotKit chat | 8768 | Vite dev server with CopilotSidebar |
| Intelligence API | 4201 | CopilotKit Intelligence backend |
| Headroom | 8787 | Context compression proxy |