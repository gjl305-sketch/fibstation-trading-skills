# Self-Hosted CopilotKit Intelligence Backend Integration

Wiring a Vite+React frontend to an existing self-hosted CopilotKit Intelligence Docker stack.

## Prerequisites

- CopilotKit Intelligence running: `docker ps` shows `copilotkit-intelligence-*` containers
- Intelligence API accessible: check `docker inspect copilotkit-intelligence-intelligence-1` for port mapping
- Node.js 18+ with npm/pnpm/yarn

## Step-by-Step

### 1. Find the License Key

The Intelligence container has a public license key in its JWT token. Extract it from the container logs or inspect:

```bash
# Check container logs for active license
docker logs copilotkit-intelligence-intelligence-1 --tail 30
# Look for: "licenseToken" or "License token active" or "publicApiKey"
# OR check env
docker exec copilotkit-intelligence-intelligence-1 env | grep LICENSE
```

The license key is a public project identifier (not secret), stored client-side.

### 2. Create a Vite+React App

```bash
mkdir copilotkit-chat && cd copilotkit-chat
npm init -y
npm install vite @vitejs/plugin-react react react-dom typescript @types/react @types/react-dom --save-dev
npm install @copilotkit/react-core --save
```

`package.json` scripts:
```json
{
  "scripts": { "dev": "vite", "build": "vite build", "preview": "vite preview" }
}
```

### 3. App Entry Point

`src/App.tsx` — minimum viable CopilotKit chat connected to Intelligence:
```tsx
import "@copilotkit/react-core/v2/styles.css";
import { CopilotKit, CopilotSidebar } from "@copilotkit/react-core/v2";

function App() {
  return (
    <CopilotKit
      runtimeUrl={import.meta.env.VITE_INTELLIGENCE_URL}
      publicLicenseKey={import.meta.env.VITE_COPILOTKIT_LICENSE_KEY}
      useSingleEndpoint
    >
      <div style={{ height: "100vh", background: "#0B0E14" }}>
        <CopilotSidebar defaultOpen />
      </div>
    </CopilotKit>
  );
}
export default App;
```

Key props:
- `runtimeUrl` — point to Intelligence server (`http://localhost:4201`)
- `useSingleEndpoint` — required for Intelligence backend (multi-route won't work)
- `publicLicenseKey` — the JWT extracted from container env
- Import from `@copilotkit/react-core/v2` (compatibility bridge, not legacy root import)

### 4. Environment

`.env` file:
```env
VITE_INTELLIGENCE_URL=http://localhost:4201
VITE_COPILOTKIT_LICENSE_KEY=eyJ...
```

Vite exposes `VITE_` prefixed vars to the client automatically.

### 5. AG-UI Endpoint on Dashboard Server

If integrating with an existing HTTP dashboard, expose an AG-UI info endpoint:
```python
# In your HTTP server handler:
if self.path == "/api/agui/info":
    self._json({
        "type": "state_snapshot",
        "agents": agent_state_dict,
        "portfolios": ["alpaca", "moomoo-paper", "moomoo-live"],
        "copilotkit_integration": True,
    })
```

The dashboard can then open the CopilotKit chat in a new tab or iframe.

### 6. Add Dashboard Link

In the dashboard sidebar, add:
```html
<a href="http://localhost:8768" target="_blank" class="nav-item"
   style="color:var(--accent);font-weight:600;">
  🤖 AI Chat
</a>
```

## Architecture

```
Browser (Vite+React on 8768)
    │
    ├── CopilotKit provider → runtimeUrl: localhost:4201
    │                           └── CopilotKit Intelligence Docker
    │                               ├── intelligence (port 4201)
    │                               ├── postgres (port 5432)
    │                               └── redis (port 6379)
    │
    └── Dashboard server (Python on 8769)
        └── /api/agui/info → agent + portfolio state
```

## Verification

```bash
# Chat app
curl -s http://localhost:8768/ | head -1
# Should return: <!DOCTYPE html>...

# Intelligence
curl -s http://localhost:4201/health || curl -s -o /dev/null -w "%{http_code}" http://localhost:4201/
# Should return: 200

# Dashboard AG-UI endpoint
curl -s http://localhost:8769/api/agui/info
# Should return JSON with copilotkit_integration: true
```

## Known Issues
- `@copilotkit/react-core@^2.0.0` doesn't exist as stable (use `^1.61.0`); the `/v2` subpath export exists on v1.x
- Intelligence uses single-route protocol — must set `useSingleEndpoint` on CopilotKit provider
- The AG-UI info endpoint is optional but recommended for dashboard integration
- License key is public (client-side) — no need to keep secret