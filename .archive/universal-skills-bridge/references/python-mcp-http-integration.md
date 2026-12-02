# Python MCP Server Integration via HTTP Transport

Many Python-based MCP servers support HTTP (streamable-http) transport alongside stdio. HTTP transport avoids the interactive-stdin problems that plague `hermes mcp add` with subprocess-based servers (prompt piping, tool-enable confirmation, connection-closed errors).

## Generic Workflow

```
pip install <package>          # or: uv pip install <package>
<package> serve --http --port XXXX
hermes mcp add <name> --url http://127.0.0.1:XXXX/mcp
```

The `--url` path cleanly detects tools without the interactive "Enable all N tools?" prompt that stdio servers require.

## Example: code-review-graph

```bash
# 1. Install
uv pip install code-review-graph

# 2. Build graph for a repo
code-review-graph build --repo /path/to/project

# 3. Start HTTP MCP server (background)
code-review-graph serve --repo /path/to/project --http --port 5555

# 4. Register in Hermes
hermes mcp add code-review-graph --url http://127.0.0.1:5555/mcp

# Answer: Does this require auth? [Y/n]: n
```

30 tools become available: graph queries, blast-radius analysis, semantic search, context minimization.

## Why HTTP Over Stdio

| Aspect | stdio (--command) | HTTP (--url) |
|--------|-------------------|--------------|
| Interactive prompts | Required (auth + tool enable) | None |
| Restart handling | Hermes manages subprocess | Manual (restart server) |
| Multi-client | No | Yes |
| Process lifecycle | Tied to Hermes session | Independent |
| Windows reliability | PATH issues, .cmd vs .exe | Clean TCP |

## Pitfalls

- **Graph must be built before serve.** `code-review-graph serve` without a built graph reports 0 nodes/edges.
- **Port conflicts.** Use `netstat -ano | findstr :XXXX` to check before starting.
- **Persist via Task Scheduler.** HTTP MCP servers don't auto-restart — add a launch script to Windows Task Scheduler if needed across reboots.
- **Background vs foreground.** Use `terminal(background=true)` for the server, then independently add via `hermes mcp add --url`.
- **MCP endpoint is /mcp, not root.** The URL is `http://127.0.0.1:5555/mcp` not just the host.