# CloakBrowser as Hermes CDP Backend

## The Pattern

CloakBrowser can serve as the CDP backend for Hermes browser tools, replacing Chrome DevTools MCP for stealth browsing:

1. Start CloakBrowser in persistent mode with CDP endpoint
2. Connect Hermes via `browser.cdp_url` in config.yaml
3. All `browser_navigate`, `browser_click`, `browser_snapshot`, etc. route through CloakBrowser's stealth Chromium

## Step-by-Step

### 1. Start CloakBrowser as CDP Server

```python
# cdp-server.py — run as background process
from cloakbrowser import launch
import time

browser = launch(
    headless=False,       # headed = harder to detect
    humanize=True,         # Bézier mouse curves, natural typing
    # proxy="http://user:pass@residential:port",  # optional
    # geoip=True,          # auto-detect timezone from proxy
)

# CloakBrowser exposes CDP on the default Playwright port
cdp_url = browser.contexts[0].pages[0].context.browser.ws_endpoint
print(f"CDP endpoint: {cdp_url}")

# Keep alive
try:
    while True:
        time.sleep(60)
except KeyboardInterrupt:
    browser.close()
```

### 2. Configure Hermes

```yaml
# In config.yaml
browser:
  cdp_url: "ws://127.0.0.1:9222/devtools/browser/<id>"
```

### 3. Connect via /browser connect

```bash
/browser connect ws://127.0.0.1:9222/devtools/browser/<id>
```

## Why This Works

CloakBrowser patches fingerprints at the C++ level — canvas, WebGL, audio, fonts, GPU, screen, WebRTC, network timing, automation signals. Sites see a real browser because it IS a real browser. Chrome DevTools MCP uses standard Chromium which gets detected.

## Docker Alternative

```bash
docker run -d --name cloakbrowser -p 9222:9222 cloakhq/cloakbrowser
# Then connect Hermes to ws://127.0.0.1:9222
```

## Pitfalls

- **First launch downloads ~200MB** — binary cached after first run
- **Free binary degrades** as anti-bot systems evolve — Pro recommended for production
- **CDP URL changes every launch** — CloakBrowser creates a new browser instance each time
- **Windows headed mode** may need a display server — use headless=False with RDP or physical display
