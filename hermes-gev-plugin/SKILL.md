---
name: hermes-gev-plugin
description: Repair the Hermes God's Eye View plugin and globe engine.
---

# Hermes God's Eye View plugin

## Layout
- Plugin: `~/AppData/Local/hermes/plugins/gods-eye-view` (catalog git checkout, detached HEAD)
- Engine: `~/gods-eye-view` (upstream bilawalsidhu/gods-eye-view, must be a git checkout)
- Config: `~/AppData/Local/hermes/plugin-data/gods-eye-view/config.json` -> `{root,node,npm_cli,port,node_version}`
- Node must be >=24.14 <25 or >=26 <27: `~/AppData/Local/hermes/tools/node-26.12.1-win32-x64`

## Wiring (order matters)
1. `npm ci` in the engine checkout (NOT in the plugin, unless running its own tests).
2. `hermes gev configure --root <engine> --node <node.exe>` (validates origin + engine range; refuses if the old port is live).
3. Plugin needs `plugins.enabled` in `~/.hermes/config.yaml` AND a Desktop restart to mount its backend.

## Where the backend actually lives
Plugin routes (`/api/plugins/gods-eye-view/*`) mount only in the dashboard FastAPI app (`hermes_cli.web_server`). The aiohttp gateway on :8644 returns `404: Not Found` for every plugin route — that is not a fault. Prove mounting in-process with the `hermes-agent` venv python (3.11, has fastapi/httpx/psutil):
```python
sys.path.insert(0, hermes-agent); from hermes_cli.web_server import app
from hermes_cli import web_server_dashboard as wsd; wsd._mount_plugin_api_routes()
print([r.path for r in app.routes if 'gods-eye-view' in getattr(r,'path','')])
```
Expect 7 routes; a 401 on request is the auth gate, not a missing mount.

## Pitfalls (each cost a debugging round)
- `/status` must stay side-effect free: the backend tests mock `_port_open` and fail with `unmocked port probe` if status() inspects ports or processes. Use the in-memory `last_seen` grace window instead.
- On this box `/api/setup/status` answers in 2–18s. A 5s probe timeout made `running` flap and swapped the live globe for the empty state. Probe timeout 15s + 90s grace window.
- The engine must be launched by the plugin (or with `GEV_EMBED_FRAME_ANCESTORS=*`), otherwise `?embed=1` keeps `X-Frame-Options: DENY` and the SandboxedFrame renders blank. `_server_pid()` only adopts a process whose exe+cwd+vite.js match, so a hand-started `npm run dev` gets adopted but stays unframable.
- MSYS `curl -o /dev/null -w %{size_download}` reports 0 bytes even on a 200 image; write to a real file to judge downloads.
- Engine binds `[::1]:4173` only (`--host localhost`); probe `http://localhost`, not `127.0.0.1`.

## Verify
```bash
python -m unittest discover -s tests/backend -p "test_*.py"   # 36 pass (venv py3.11)
npm test                                                     # 14 pass (needs npm ci in plugin)
hermes plugins doctor gods-eye-view                          # manifest+import OK
curl -s -D- -o /dev/null "http://localhost:4173/?embed=1" | grep -ci 'frame-ancestors\|x-frame-options'  # 0 = framable
```
Render check without a local browser tool: run puppeteer from inside the engine checkout (so bare `import puppeteer` resolves), goto `http://localhost:4173/?embed=1`, assert a `canvas` with non-zero width and no `pageerror`.
