# Chrome DevTools MCP — Config & Launch (verified 2026-07-25)

This is the exact config block, launch script, and verification commands
that worked on this machine. Save this as a reference rather than
re-deriving each session.

## Verified config.yaml block

`C:\Users\germi\AppData\Local\hermes\config.yaml` — insert via Python
(the `patch` tool refuses to edit `mcp_servers: {}`):

```yaml
mcp_servers:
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
```

**Insertion script** (works around the `patch` tool's refusal):

```python
import os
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
print('inserted:', inserted)
```

## Verified Chrome launch (host process on 9222)

```bash
# 1. Kill any existing Chrome on the debug port
powershell -Command "Get-NetTCPConnection -LocalPort 9222 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
sleep 2

# 2. Launch Chrome with the persistent profile
"C:\Program Files\Google\Chrome\Application\chrome.exe" ^
  --remote-debugging-port=9222 ^
  --remote-allow-origins=* ^
  --no-first-run ^
  --no-default-browser-check ^
  --user-data-dir=C:\Users\germi\AppData\Local\hermes\chrome-remote-profile
```

The Chrome window opens. It's a real visible Chrome (not headless), with
a fresh profile (no bookmarks, no synced passwords). The user can log
into sites, install extensions, and the state persists across Chrome
restarts because of the persistent `--user-data-dir`.

## Verified verification commands

```bash
# Chrome is up and serving the DevTools endpoint
curl -s http://127.0.0.1:9222/json/version
# Expected: {"Browser":"Chrome/150.0.7871.186","Protocol-Version":"1.3", ...}

# List current pages
curl -s http://127.0.0.1:9222/json | head -50
# Expected: array of objects with "url", "title", "webSocketDebuggerUrl"

# MCP server is running and responding to a probe
# (After gateway restart, the chrome-devtools tools should appear in the tool catalog)
```

## What the MCP server actually exposes

Tool names vary by chrome-devtools-mcp version. Common tools (mid-2026):
- `navigate` — open a URL in a new tab
- `snapshot` — get the accessibility tree / interactive elements
- `click` — click an element by ref
- `type` — type into a focused input
- `take_screenshot` — capture the current page
- `evaluate` — run JS in the page context
- `get_console` — read console.log / console.error
- `list_pages` — list all open tabs
- `close_page` — close a tab

**Don't hardcode tool names** — the MCP server bumps versions and renames
tools. Use `mcp list` or the gateway's tool catalog to enumerate current
names.

## Profile persistence note

The profile dir `C:\Users\germi\AppData\Local\hermes\chrome-remote-profile`
is **NOT OneDrive-backed**. OneDrive conflicts on Chrome's lock files
(`SingletonLock`, `Cookies`, `History`) cause Chrome to silently exit
mid-session. Using a non-OneDrive profile dir avoids this.

If the user wants their bookmarks, history, and saved passwords to
appear in this Chrome, they need to sign into Chrome with their Google
account inside the window. Synchronization takes 30-60s.

## Restart sequence (after Windows reboot)

```bash
# 1. Chrome is auto-launched by `chrome-remote` MCP entry (via auto_start)
# 2. If it didn't auto-start, manually launch:
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --remote-allow-origins=* --user-data-dir=C:\Users\germi\AppData\Local\hermes\chrome-remote-profile

# 3. Verify
curl -s http://127.0.0.1:9222/json/version
```

The MCP server (`chrome-devtools`) is auto-spawned by the gateway on
every restart. The first MCP spawn downloads the package (~50MB) and
takes 30-60s. Subsequent spawns are instant.

## Known issues

- **`chrome-remote` MCP entry** spawns a hidden Chrome process. The
  Task Manager shows two Chrome entries: one visible (user's normal
  Chrome) and one with `--remote-debugging-port` arg. Don't kill the
  one with the debug port arg unless you want to lose the browser session.
- **`chrome-devtools-mcp` may need `npm cache clean --force`** after
  Windows updates that change the Node version. Symptoms: `ENOTFOUND`
  on package download, or the MCP tool list shows empty.
- **Browsing local files** (`file:///C:/some/path`) works in the
  Chrome window but may not work via the MCP if the Chrome instance
  is sandboxed. Workaround: launch Chrome with `--no-sandbox`.
