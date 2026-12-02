# CodeGraph set up on the Fib Station codebase (2026-08-12)

Target: `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23` — the Fib Station
repo (multi-language: 220 Python, 35 tsx, 21 TS, 8 JS, 5 YAML; contains
`windows_fib_station_server.py`, `fibstation-app/`, `bridge/`, `scripts/`).

## Install + build (exact commands that worked)

```bash
# MSYS bash PATH fix so the npm-global binary resolves:
export PATH="$(cygpath -u "$APPDATA")/npm:$PATH"

npm i -g @colbymchenry/codegraph        # -> v1.5.0, installed to %APPDATA%/npm/codegraph
cd /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23
codegraph init                          # builds .codegraph/ + full graph in one step
codegraph install --target auto --location global --yes   # non-interactive MCP wiring
```

Installer `codegraph install` (with `--yes`) auto-configured, all global:
- Claude Code (`~\.claude.json`, `~\.claude\settings.json`, `~\.claude\CLAUDE.md`)
- Codex CLI (`~\.codex\config.toml`, `~\.codex\AGENTS.md`)
- opencode (`~\.config\opencode\opencode.jsonc`, `AGENTS.md`)
- **Hermes Agent** (`C:\Users\germi\AppData\Local\hermes\config.yaml`)

## Hermes config.yaml block written (verified lines 275-282)

```yaml
mcp_servers:
  codegraph:
    command: codegraph
    args:
      - serve
      - --mcp
    timeout: 120
    connect_timeout: 60
    enabled: true
```
Note: Hermes MCP tools need a NEW session/gateway restart to load (they register at
startup). The `codegraph` entry also appeared in `platform_toolsets.cli` as
`mcp-codegraph`.

## Verified graph output (`codegraph status`)

- Files: 289 · Nodes: 5,916 · Edges: 13,768 · DB 17.38 MB · Journal: wal
- Node kinds: import 1532, function 1448, method 1229, variable 961, class 285,
  file 284, constant 111, interface 32, type_alias 12, property 11, component 10, route 1
- Langs: python 220, tsx 35, typescript 21, javascript 8, yaml 5

## Verified explore (`codegraph explore "windows_fib_station_server"`)

Returned 32 symbols across 2 files with blast radius (callers + "no covering tests"
warnings) and verbatim line-numbered source — confirming the MCP/CLI query path works.

## Auto-sync check

A pending change surfaced after init ("Modified: 1 files"); `codegraph sync` resolved
it in 2.0s ("55 nodes"). Auto-sync is the default going forward — nothing to re-run on
normal edits.

## Notes for next session

- Graph lives at `<repo>/.codegraph/codegraph.db`, gitignored, local-only, no cloud.
- `codegraph explore` is the diagnostic to confirm a build is queryable.
- If a future run says "CodeGraph not initialized", the project dir was changed/wiped —
  just re-run `codegraph init` there.
