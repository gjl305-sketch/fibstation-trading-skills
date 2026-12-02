---
name: chrome-devtools-mcp
description: Install + operate chrome-devtools-mcp on Windows.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, macos, linux]
metadata:
  hermes:
    tags: [chrome, devtools, mcp, browser, automation, cdp]
    category: devops
when_to_use:
  - User asks to "install Chrome DevTools" or "set up the MCP browser"
  - chrome-devtools-mcp is in the MCP catalog but no tools are showing up
  - Browser tool calls return "browser_navigate timeout" or "Failed to read: Connection refused"
  - User wants to drive the actual installed Chrome (not Browserbase)
  - Tests need real Chrome with authenticated sessions, persistent cookies, or extensions
when_not_to_use:
  - User is happy with the Hermes built-in browser tool (Browserbase-backed)
  - Standalone Playwright/Puppeteer scripts — use the playwright skill instead
  - No Chrome installed on the host (install Chrome first)
---

# Chrome DevTools MCP (Windows)

This skill wires the `chrome-devtools-mcp` stdio server into Hermes so the
agent can drive a real Chrome instance via the Chrome DevTools Protocol.
Without this, the agent is limited to the in-Hermes browser tool (Browserbase
proxies) — useful for read-only scrapes, but it can't keep cookies, sessions,
or extensions between runs.

This skill is **separate from** the `browser` skill (which is the in-Hermes
wrapper) and the `fib-station-dashboard` skill (which references Chrome
DevTools MCP only as a one-line `--remote-allow-origins=*` note).

## Two-Component Launch (the pattern that actually works)

`chrome-devtools-mcp` is a **stdio MCP server**. It does NOT launch Chrome
itself by default — it connects to a Chrome instance already running with
remote debugging enabled. The full pattern is:

1. **Host Chrome** with `--remote-debugging-port=9222` (long-running, persistent)
2. **MCP server** runs as a stdio child process, connecting to the host via
   `--browserUrl=http://127.0.0.1:9222`

If you skip step 1 and let the MCP server spawn its own Chrome, you get
ephemeral Chrome with no persistent state, no auth cookies, no extensions.
The MCP server may also pick the wrong Chrome binary (YMMV).

## Step 1: Host Chrome on a debug port

```bash
# Kill any existing Chrome on 9222
powershell -Command "Get-NetTCPConnection -LocalPort 9222 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"

# Launch Chrome with remote debugging + a persistent profile directory
# The profile dir must be writable and outside the OneDrive bundle (Chromium
# files-in-use conflicts happen on OneDrive).
"C:\Program Files\Google\Chrome\Application\chrome.exe" \
  --remote-debugging-port=9222 \
  --remote-allow-origins=* \
  --no-first-run \
  --no-default-browser-check \
  --user-data-dir=C:\Users\germi\AppData\Local\hermes\chrome-remote-profile
```

**Why `--remote-allow-origins=*`**: Chrome 150+ rejects DevTools Protocol
WebSocket connections from any origin not explicitly allowed. Without
this flag, the MCP server's handshake fails with `Handshake status 403
Forbidden - Rejected an incoming WebSocket connection`. This is the
#1 cause of "MCP installed but no tools work".

**Why a separate profile dir**: OneDrive conflicts on Chromium's lock files
(`SingletonLock`, `Cookies`, `History`) cause Chrome to refuse to start or
silently exit. Use `%LOCALAPPDATA%\hermes\chrome-remote-profile\` (or any
non-OneDrive path) to avoid this.

**Verify the host Chrome is up**:
```bash
curl -s http://127.0.0.1:9222/json/version | head -5
# {"Browser":"Chrome/150.0.7871.186","Protocol-Version":"1.3","User-Agent":"Mozilla/5.0..."}
```

## Step 2: Wire chrome-devtools-mcp into config.yaml

The `patch` tool refuses to edit `mcp_servers: {}` in `config.yaml`. Use
Python to insert the entry:

```python
path = r"C:\Users\germi\AppData\Local\hermes\config.yaml"
with open(path, 'r') as f:
    lines = f.readlines()
new_block = '''mcp_servers:
  chrome-devtools:
    command: npx
    args:
      - -y
      - chrome-devtools-mcp@latest
      - --browserUrl=http://127.0.0.1:9222
    timeout: 180
    connect_timeout: 120
    enabled: true
    auto_start: true
  chrome-remote:
    command: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
    args:
      - --remote-debugging-port=9222
      - --remote-allow-origins=*
      - --no-first-run
      - --no-default-browser-check
      - --user-data-dir=C:\\Users\\germi\\AppData\\Local\\hermes\\chrome-remote-profile
    timeout: 60
    enabled: true
    auto_start: true
'''
out, inserted = [], False
for line in lines:
    out.append(line)
    if line.strip() == 'mcp_servers: {}' and not inserted:
        out.pop()
        out.append(new_block)
        inserted = True
with open(path, 'w') as f:
    f.writelines(out)
```

**Why two entries**: `chrome-devtools` is the MCP server (stdio). `chrome-remote`
launches the host Chrome so debug port 9222 is up. If you skip the
`chrome-remote` entry, the agent has to manually launch Chrome on every
boot. The `auto_start: true` makes the gateway spawn it.

**Why `timeout: 180` and `connect_timeout: 120`**: First-run `npx -y
chrome-devtools-mcp@latest` downloads the package (~50MB) and can take
30-60s. The MCP client default timeouts (10-30s) kill the connection
before the download completes. The longer timeouts prevent this.

## Step 3: Verify end-to-end

After restarting the gateway, the chrome-devtools tools should appear in
the tool catalog. Test with:

```python
# Use any browser tool the MCP exposes — e.g. navigate
import time
# (gateway restart takes 10-15s)
time.sleep(15)
# Browse a page via the MCP — the exact tool name depends on the chrome-devtools-mcp version
# Common ones: navigate, snapshot, take_screenshot, click, type, evaluate
```

**Symptom table** (what to check if tools are missing):

| Symptom | Cause | Fix |
|---|---|---|
| No `chrome-devtools` tools in catalog | MCP entry not loaded, or `npx` can't find package | `npx -y chrome-devtools-mcp@latest --help` from cli should download + show help |
| `Handshake status 403 Forbidden` from MCP | Host Chrome rejects DevTools connections | Add `--remote-allow-origins=*` to Chrome args |
| `Failed to read: Connection refused` | Host Chrome not running on 9222 | `curl http://127.0.0.1:9222/json/version` — should return Chrome info |
| `Error: raw socket is not allowed` | MCP client refuses raw socket transport | Use `--browserUrl` (HTTP/WebSocket), not raw socket |
| `chrome.exe process exits immediately after launch` | OneDrive profile-dir conflict | Move `--user-data-dir` to non-OneDrive path |
| `MCP process dies after first request` | timeout too short for first-run download | Increase `timeout` to 180s, `connect_timeout` to 120s |
| `Chrome launches but stays blank on localhost:9222` | DevTools UI requires HTTP request to `/json` | Not a problem — Chrome is up; access via `/json/version` endpoint |

## Why NOT just use the Hermes built-in browser tool?

The built-in `browser_navigate` / `browser_snapshot` / `browser_console`
tools are easy and work out of the box. They're backed by Browserbase
proxies (with stealth warning). Use them when:
- You're scraping a public site that doesn't block bots
- You don't need to keep cookies or sessions between runs
- You don't need installed extensions (e.g. React DevTools, ad blockers)

Use **chrome-devtools-mcp** when:
- You need authenticated sessions to persist (logged-in dashboards, API keys
  in localStorage, etc.)
- You need extensions installed (e.g. Redux DevTools to inspect app state)
- You're testing your own app and don't want proxies in the way
- You need finer-grained control (Network throttling, CPU throttling,
  mobile emulation, geolocation spoofing)
- The in-Hermes browser tool returned a "bot detected" / "captcha" error

## Pitfalls

- **Don't use the OneDrive user-data-dir.** Chromium takes a `SingletonLock`
  on the profile; if Chrome tries to read the profile while OneDrive is
  syncing, Chrome silently exits. Use `%LOCALAPPDATA%\hermes\chrome-remote-profile\`.
- **First run is slow.** `npx -y chrome-devtools-mcp@latest` downloads the
  package on first MCP spawn. With timeout=180s, this completes. With
  timeout=30s (the default), the connection is dropped before the download
  finishes and the gateway retries forever.
- **`--remote-allow-origins=*` is required on Chrome 150+.** Earlier Chrome
  versions accepted all origins; newer ones reject. If you skip the flag,
  the MCP server can't connect to the host Chrome regardless of any other
  config.
- **Don't `taskkill /F /IM chrome.exe` blindly.** It kills the user-facing
  Chrome (with all their tabs) too. Use `Get-NetTCPConnection -LocalPort 9222`
  to find the debug-port-specific PID, then kill that one.
- **`chrome-remote` MCP entry may show as "always running" in tools list.**
  The `auto_start: true` makes it a long-running process. Dashboard pages
  may show it as "stuck" when it's actually healthy — just `curl
  http://127.0.0.1:9222/json/version` to confirm.
- **MCP server needs fresh `npx` cache** if Hermes is restarted after a
  Windows update. `npm cache clean --force` and let the next launch
  re-download.
- **The host Chrome is NOT headless.** It's a real visible Chrome window.
  If you need headless mode, change `--headless` to args and verify
  `--remote-debugging-port` still works under headless mode.
- **The MCP server doesn't share state with the Hermes built-in browser tool.**
  They're independent Chrome instances. Don't assume a session cookie from
  one is available in the other.

## Alternative: control the host Chrome via the `computer` skill

If you want Claude to see the actual pixels and use coordinates, the
`computer` skill (Claude Computer Use) can drive the host Chrome via
screenshot + mouse + keyboard. Pair it with `chrome-devtools-mcp` for
fine-grained control when needed.

## Related Files

- `references/chrome-devtools-mcp-config-2026-07-25.md` — the exact
  `config.yaml` block and the launch script that worked on this machine
- `references/chrome-9222-host-launch-script-2026-07-25.md` — the
  `taskkill -LocalPort 9222` + `chrome --remote-debugging-port` pattern
  in a copy-paste-ready file
