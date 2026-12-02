# Chrome DevTools MCP Setup on Windows

## Overview

Chrome DevTools MCP (`chrome-devtools-mcp@latest`) exposes browser DevTools capabilities (DOM inspection, network capture, console logs, screenshots) as MCP tools. On Windows, it needs a running Chrome instance with remote debugging enabled.

## Setup Steps

### 1. Launch Chrome with Remote Debugging

Chrome MUST be running with `--remote-debugging-port` before the MCP server connects:

```
Start-Process -FilePath 'C:\Program Files\Google\Chrome\Application\chrome.exe' -ArgumentList '--remote-debugging-port=9222 --user-data-dir=C:\Users\germi\AppData\Local\Temp\chrome-debug --no-first-run --new-window about:blank'
```

**Parameters explained:**
- `--remote-debugging-port=9222` — enables DevTools Protocol on port 9222
- `--user-data-dir=...` — creates a separate profile so the debug instance doesn't interfere with your normal browsing
- `--no-first-run` — suppresses first-run dialogs
- `--new-window about:blank` — opens a blank tab

**Verify it's listening:**
```
netstat -ano | grep 9222
```
Should show `LISTENING` on `127.0.0.1:9222`.

### 2. Get Chrome Version (Optional)

```
curl -s http://127.0.0.1:9222/json/version | python -c "import json,sys; d=json.load(sys.stdin); print(f'Chrome: {d.get(\"Browser\",\"?\")}')"
```

### 3. Configure Hermes MCP

In `config.yaml` under `mcp_servers`, use `--browserUrl` (NOT `--autoConnect`):

```yaml
mcp_servers:
  chrome-devtools:
    args:
    - -y
    - chrome-devtools-mcp@latest
    - --browserUrl
    - http://127.0.0.1:9222
    command: npx
    connect_timeout: 3.0
```

**Why `--browserUrl` over `--autoConnect`:**
- `--autoConnect` requires Chrome to be running with Chrome 144+ and may fail if Chrome's user data directory doesn't match
- `--browserUrl http://127.0.0.1:9222` explicitly connects to the known debugging endpoint
- More reliable across Windows user sessions and profile directories

### 4. Test the Connection

Send an MCP `tools/list` request:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | timeout 5 npx -y chrome-devtools-mcp@latest --browserUrl http://127.0.0.1:9222
```

Expected: 30+ tools returned including `navigate_page`, `click`, `take_screenshot`, `evaluate_script`, `take_snapshot`, `list_network_requests`, etc.

## Persistence

When running in a Hermes session, Chrome launched via `Start-Process` will persist across turns as long as the process isn't killed. For 24/7 persistence:

1. Add `--remote-debugging-port=9222` to the Chrome shortcut or registry
2. Or create a Task Scheduler entry with Logon trigger that launches Chrome with these flags
3. Or launch Chrome via Hermes `terminal(background=true, ...)` at session start

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|------------|-----|
| `tools/list` returns empty or connection refused | Chrome not running, wrong port, or Chrome not started with `--remote-debugging-port` | Verify `netstat -ano | grep 9222` shows LISTENING. Restart Chrome with debug flag. |
| `ERR_CONNECTION_REFUSED` | Chrome launched but in a sandboxed/user data dir without debug access | Use explicit `--user-data-dir` flag. Kill all Chrome instances and restart with the correct flags. |
| `--autoConnect` fails silently | Chrome version < 144, or user data directory mismatch | Switch to `--browserUrl` instead. |
| Multiple Chrome debugger targets | Each Chrome window has its own debugging session | Only one Chrome instance should have `--remote-debugging-port`. Kill extras. |

## Tools Exposed (30+)

Core tools provided by `chrome-devtools-mcp`:
- **Navigation**: `navigate_page`, `new_page`, `close_page`, `select_page`, `list_pages`
- **Input**: `click`, `fill`, `fill_form`, `type_text`, `press_key`, `hover`, `drag`
- **DOM**: `take_snapshot` (a11y tree), `take_screenshot`
- **Debugging**: `evaluate_script`, `get_console_message`, `list_console_messages`
- **Network**: `list_network_requests`, `get_network_request`
- **Performance**: `performance_start_trace`, `performance_stop_trace`, `performance_analyze_insight`, `lighthouse_audit`
- **Emulation**: `emulate` (viewport, network, geolocation), `resize_page`
- **Memory**: `take_heapsnapshot`
- **Other**: `wait_for`, `handle_dialog`, `upload_file`
