# Browser Tool Fallback: mcporter + chrome-devtools MCP

When the built-in `browser_*` tools fail (Camofox unavailable, browser process not responding), fall back to calling chrome-devtools MCP tools directly via `mcporter`.

## Prerequisite

Chrome must be running with remote debugging enabled:

```
# Windows
chrome.exe --remote-debugging-port=9222

# Or headless
chrome.exe --headless --disable-gpu --remote-debugging-port=9222
```

Verify: `curl http://127.0.0.1:9222/json/version` should return Chrome version info.

## Pattern

```bash
npx -y mcporter@latest call --stdio \
  "npx -y chrome-devtools-mcp@latest --no-usage-statistics --browserUrl http://127.0.0.1:9222" \
  --name cdp \
  <tool-name> '<json-params>' \
  --output json
```

## Operation Mappings

| Built-in browser tool | chrome-devtools MCP equivalent | Notes |
|----------------------|-------------------------------|-------|
| `browser_navigate(url)` | `navigate_page` with `{"type": "url", "url": "<url>"}` | |
| `browser_snapshot()` | `take_snapshot` | Returns accessibility tree text |
| `browser_click(ref="@eN")` | `click` with `{"objectId": "<id>"}` | Need to resolve ref to objectId first via snapshot |
| `browser_type(ref, text)` | `type` with `{"objectId": "<id>", "text": "<text>"}` | Same ref resolution needed |
| `browser_console()` | `evaluate_script` with script grabbing `console` entries | Or check `list_console_messages` |
| `browser_scroll(direction)` | `evaluate_script` with `window.scrollBy(0, 500)` | Direction: down=+500, up=-500 |
| `browser_press(key)` | `press_key` with `{"key": "<key>"}` | e.g. "Enter", "Tab" |
| `browser_back()` | `navigate_page` with `{"type": "back"}` | |

## Pitfalls

1. **mcporter startup is slow.** Each call spawns a new process. For multi-step browser interactions, chain calls or use a script.
2. **objectId from snapshot.** Take a snapshot first, find the element's `objectId` in the response, then use it in click/type calls.
3. **JSON escaping.** Wrap params in single quotes to avoid shell escaping issues with nested JSON.
4. **Port 9222 not accessible from WSL.** If Chrome is running in Windows but the agent is in WSL, use `host.docker.internal` or the Windows host IP instead of `127.0.0.1`.
5. **chrome-devtools-mcp version pinning.** Pin to a known version or accept drift. `@latest` may break if the MCP tool changes its tool schema.
