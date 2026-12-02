# DC HTML Dashboard Deployment Pattern

## Overview

When deploying a self-contained DC (Design Component) HTML dashboard to replace an existing Docker-based dashboard on Windows:

1. **Replace the Docker container's static content** — don't deploy on a parallel port. The user looks at the Docker URL. Use `docker cp` via PowerShell to overwrite the container's `dist/index.html`.

2. **Support files**: DC HTMLs often reference sibling JS files (`support.js`, `image-slot.js`). Copy those alongside.

3. **Fallback URL pattern**: The DC's live data fetch should try the proxy path first, then fall back to the Python server directly. Docker's Express proxy may not route all API calls correctly.

## Windows docker cp

On MSYS bash, `docker cp` fails because path translation adds `C:\c\...`. Use PowerShell:

```powershell
powershell.exe -Command "docker cp 'C:\path\to\file.html' container-name:/app/dist/index.html"
```

## DC HTML Live Data Wiring

When the DC HTML needs live API data, the `liveFetchAgents()` function should use a fallback chain:

```javascript
async liveFetchAgents() {
    try {
        // First try: proxy through the serving container
        const resp = await fetch('/api/hermes/agents');
        if (!resp.ok) {
            // Fallback: direct to Python server
            const resp2 = await fetch('http://127.0.0.1:8767/api/hermes/agents');
            ...
        }
        ...
    } catch (err) {
        console.warn('liveFetchAgents:', err);
    }
}
```

## Critical: Express Route vs Static Middleware

When the Docker container runs Express (e.g., fib-station), the `app.get("*")` wildcard catches ALL unmatched routes. API proxy routes defined BEFORE the wildcard should match, but `express.static()` middleware may intercept first. If the proxy isn't working, use the direct Python server URL as the primary data source.

## Files
| File | Purpose |
|------|---------|
| `fibo_dashboard_server.py` | Python HTTP server on port 8767 |
| `dashboard-v2.html` | DC HTML (self-contained, 239KB) |
| `support.js`, `image-slot.js` | DC runtime support files |

## Pitfalls
- `docker cp` changes are lost on container restart — must rebuild or re-copy
- The DC's `support.js` uses relative paths (`./support.js`) — keep it in same dir as HTML
- Agent IDs must match between the DC's hardcoded defaults and the API response
