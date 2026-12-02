# mcp-server-time McpError break + fix — 2026-08-04 reproduction

## Symptom
`uvx mcp-server-time` crashed on every launch with:
```
Traceback ...
  File ".../mcp_server_time/server.py", line 12, in <module>
    from mcp.shared.exceptions import McpError
ImportError: cannot import name 'McpError' from 'mcp.shared.exceptions' (...).
Did you mean: 'MCPError'?
```
Hermes showed `mcp-time` in config as enabled but it never loaded as a tool.

## Root cause
`mcp-server-time` (latest 2026.7.10) requires `mcp>=1.23.0` but its code still
imports the old symbol `McpError`. The `mcp` Python SDK bumped 1.x → 2.0.0,
which renamed the class to `MCPError`. Unpinned `uvx mcp-server-time` resolved
`mcp==2.0.0`, so the older package's import broke.

Version boundary verified via PyPI sdist/wheel source:
- `mcp` 1.0.0 … 1.29.x → `shared/exceptions.py` has `McpError` (old name)
- `mcp` 2.0.0 → `MCPError` (new name) → breaks any server still importing
  `McpError`

## Diagnosis method (reuse this, don't guess)
1. Reproduce the crash: `timeout 60 uvx mcp-server-time < /dev/null 2>&1 | head`
2. `python -c "import urllib.request,json; d=json.load(urllib.request.urlopen('https://pypi.org/pypi/<pkg>/json'))['info']['requires_dist']"`
   → tells you the unresolved `mcp>=X` floor.
3. To confirm which SDK version owns the symbol, inspect each `mcp` version's
   `mcp/shared/exceptions.py` from its PyPI wheel
   (`packagetype=='bdist_wheel'`, `zipfile.ZipFile`).

## Fix
```bash
uvx --with "mcp<2.0.0" mcp-server-time   # boots clean, no traceback
```
Persisted in Hermes config (config.yaml is guarded — must use CLI):
```
hermes config set mcp.servers.mcp-time.args '["--with", "mcp<2.0.0", "mcp-server-time"]'
```
Verification: `timeout 60 uvx --with "mcp<2.0.0" mcp-server-time < /dev/null` →
no traceback / no ImportError = clean.

## Notes
- `hermes mcp ls` does NOT show `mcp.servers` block servers (only the
  `mcp_servers:` block). To confirm the native block, use
  `hermes config get mcp.servers.mcp-time.args`.
- Pattern generalizes: ANY unpinned `uvx mcp-*` server can break on an SDK
  major bump. Pin the SDK when a server fails with an ImportError mentioning
  a renamed symbol.
