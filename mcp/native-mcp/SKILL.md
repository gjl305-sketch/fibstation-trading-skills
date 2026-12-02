---
name: native-mcp
description: "MCP client: connect servers, register tools (stdio/HTTP)."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [MCP, Tools, Integrations]
    related_skills: [mcporter]
---

# Native MCP Client

Hermes Agent has a built-in MCP client that connects to MCP servers at startup, discovers their tools, and makes them available as first-class tools the agent can call directly. No bridge CLI needed -- tools from MCP servers appear alongside built-in tools like `terminal`, `read_file`, etc.

## When to Use

Use this whenever you want to:
- Connect to MCP servers and use their tools from within Hermes Agent
- Add external capabilities (filesystem access, GitHub, databases, APIs) via MCP
- Run local stdio-based MCP servers (npx, uvx, or any command)
- Connect to remote HTTP/StreamableHTTP MCP servers
- Have MCP tools auto-discovered and available in every conversation

For ad-hoc, one-off MCP tool calls from the terminal without configuring anything, see the `mcporter` skill instead.

## Prerequisites

- **mcp Python package** -- optional dependency; install with `pip install mcp`. If not installed, MCP support is silently disabled.
- **Node.js** -- required for `npx`-based MCP servers (most community servers)
- **uv** -- required for `uvx`-based MCP servers (Python-based servers)

Install the MCP SDK:

```bash
pip install mcp
# or, if using uv:
uv pip install mcp
```

## Quick Start

### Option A: CLI (recommended)

```bash
# Stdio server (most common)
hermes mcp add <name> --command <cmd> --args <args...> --env KEY=VALUE

# HTTP server
hermes mcp add <name> --url <endpoint> --auth header

# Examples
hermes mcp add alpaca --command uvx --args alpaca-mcp-server --env ALPACA_API_KEY=*** --env ALPACA_SECRET_KEY=***
hermes mcp add github --command npx --args -y @modelcontextprotocol/server-github --env GITHUB_PERSONAL_ACCESS_TOKEN=ghp_***

# Manage
hermes mcp list           # Show all servers + status
hermes mcp test <name>    # Test connection + discover tools
hermes mcp remove <name>  # Remove a server
hermes mcp configure <name>  # Toggle tool selection
```

### Option B: Manual config

Add MCP servers to `~/.hermes/config.yaml` under the `mcp_servers` key:

```yaml
mcp_servers:
  time:
    command: "uvx"
    args: ["mcp-server-time"]
```

Restart Hermes Agent. On startup it will:
1. Connect to the server
2. Discover available tools
3. Register them with the prefix `mcp_time_*`
4. Inject them into all platform toolsets

You can then use the tools naturally -- just ask the agent to get the current time.

## Configuration Reference

Each entry under `mcp_servers` is a server name mapped to its config. There are two transport types: **stdio** (command-based) and **HTTP** (url-based).

### Stdio Transport (command + args)

```yaml
mcp_servers:
  server_name:
    command: "npx"             # (required) executable to run
    args: ["-y", "pkg-name"]   # (optional) command arguments, default: []
    env:                       # (optional) environment variables for the subprocess
      SOME_API_KEY: "value"
    timeout: 120               # (optional) per-tool-call timeout in seconds, default: 120
    connect_timeout: 60        # (optional) initial connection timeout in seconds, default: 60
```

### HTTP Transport (url)

```yaml
mcp_servers:
  server_name:
    url: "https://my-server.example.com/mcp"   # (required) server URL
    headers:                                     # (optional) HTTP headers
      Authorization: "Bearer sk-..."
    timeout: 180               # (optional) per-tool-call timeout in seconds, default: 120
    connect_timeout: 60        # (optional) initial connection timeout in seconds, default: 60
```

### All Config Options

| Option            | Type   | Default | Description                                       |
|-------------------|--------|---------|---------------------------------------------------|
| `command`         | string | --      | Executable to run (stdio transport, required)     |
| `args`            | list   | `[]`    | Arguments passed to the command                   |
| `env`             | dict   | `{}`    | Extra environment variables for the subprocess    |
| `url`             | string | --      | Server URL (HTTP transport, required)             |
| `headers`         | dict   | `{}`    | HTTP headers sent with every request              |
| `timeout`         | int    | `120`   | Per-tool-call timeout in seconds                  |
| `connect_timeout` | int    | `60`    | Timeout for initial connection and discovery      |

Note: A server config must have either `command` (stdio) or `url` (HTTP), not both.

## How It Works

### Startup Discovery

When Hermes Agent starts, `discover_mcp_tools()` is called during tool initialization:

1. Reads `mcp_servers` from `~/.hermes/config.yaml`
2. For each server, spawns a connection in a dedicated background event loop
3. Initializes the MCP session and calls `list_tools()` to discover available tools
4. Registers each tool in the Hermes tool registry

### Tool Naming Convention

MCP tools are registered with the naming pattern:

```
mcp_{server_name}_{tool_name}
```

Hyphens and dots in names are replaced with underscores for LLM API compatibility.

Examples:
- Server `filesystem`, tool `read_file` → `mcp_filesystem_read_file`
- Server `github`, tool `list-issues` → `mcp_github_list_issues`
- Server `my-api`, tool `fetch.data` → `mcp_my_api_fetch_data`

### Auto-Injection

After discovery, MCP tools are automatically injected into all `hermes-*` platform toolsets (CLI, Discord, Telegram, etc.). This means MCP tools are available in every conversation without any additional configuration.

### Connection Lifecycle

- Each server runs as a long-lived asyncio Task in a background daemon thread
- Connections persist for the lifetime of the agent process
- If a connection drops, automatic reconnection with exponential backoff kicks in (up to 5 retries, max 60s backoff)
- On agent shutdown, all connections are gracefully closed

### Idempotency

`discover_mcp_tools()` is idempotent -- calling it multiple times only connects to servers that aren't already connected. Failed servers are retried on subsequent calls.

## Transport Types

### Stdio Transport

The most common transport. Hermes launches the MCP server as a subprocess and communicates over stdin/stdout.

```yaml
mcp_servers:
  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/home/user/projects"]
```

The subprocess inherits a **filtered** environment (see Security section below) plus any variables you specify in `env`.

### HTTP / StreamableHTTP Transport

For remote or shared MCP servers. Requires the `mcp` package to include HTTP client support (`mcp.client.streamable_http`).

```yaml
mcp_servers:
  remote_api:
    url: "https://mcp.example.com/mcp"
    headers:
      Authorization: "Bearer sk-..."
```

If HTTP support is not available in your installed `mcp` version, the server will fail with an ImportError and other servers will continue normally.

## Security

### Environment Variable Filtering

For stdio servers, Hermes does NOT pass your full shell environment to MCP subprocesses. Only safe baseline variables are inherited:

- `PATH`, `HOME`, `USER`, `LANG`, `LC_ALL`, `TERM`, `SHELL`, `TMPDIR`
- Any `XDG_*` variables

All other environment variables (API keys, tokens, secrets) are excluded unless you explicitly add them via the `env` config key. This prevents accidental credential leakage to untrusted MCP servers.

```yaml
mcp_servers:
  github:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-github"]
    env:
      # Only this token is passed to the subprocess
      GITHUB_PERSONAL_ACCESS_TOKEN: "ghp_..."
```

### Credential Stripping in Error Messages

If an MCP tool call fails, any credential-like patterns in the error message are automatically redacted before being shown to the LLM. This covers:

- GitHub PATs (`ghp_...`)
- OpenAI-style keys (`sk-...`)
- Bearer tokens
- Generic `token=`, `key=`, `API_KEY=`, `password=`, `secret=` patterns

## Troubleshooting

### "MCP SDK not available -- skipping MCP tool discovery"

The `mcp` Python package is not installed. Install it:

```bash
pip install mcp
```

### "No MCP servers configured"

No `mcp_servers` key in `~/.hermes/config.yaml`, or it's empty. Add at least one server.

### "Failed to connect to MCP server 'X'"

Common causes:
- **Command not found**: The `command` binary isn't on PATH. Ensure `npx`, `uvx`, or the relevant command is installed.
- **Package not found**: For npx servers, the npm package may not exist or may need `-y` in args to auto-install.
- **Timeout**: The server took too long to start. Increase `connect_timeout`. **npx-based servers on first run** (e.g. `chrome-devtools-mcp`) need a much higher timeout — npm downloads the package, compiles native deps, and starts the server can take 5-15s on first call. Default `connect_timeout: 3.0` will fail. Set `connect_timeout: 15.0` minimum for npx servers. Subsequent runs are faster (npm cache hit) but still benefit from 10s+ timeout.
- **Port conflict**: For HTTP servers, the URL may be unreachable.

### Windows: `MCP error -32000: Connection closed` for npm-installed CLI servers

A server whose command is a bare npm shim name (e.g. `codegraph`, installed under `%APPDATA%\npm`) dies instantly: Windows spawn cannot execute a `.cmd` shim without a shell, while running the same binary by hand works. Symptom in opencode/Claude-style clients: `✗ <server> failed — MCP error -32000: Connection closed`.

Fix — go through cmd with the resolved absolute path (or call the package entry directly with node):

```jsonc
"command": ["cmd", "/c", "C:/Users/<user>/AppData/Roaming/npm/<tool>.cmd", "serve", "--mcp"]
// or: ["node", "C:/Users/<user>/AppData/Roaming/npm/node_modules/<pkg>/npm-shim.js", ...]
```

Verify without a client by piping one line into the exact command and expecting a JSON-RPC reply:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"t","version":"1"}}}' | <command> | head -c 300
```

Keep the client's stdin OPEN while testing `tools/call` — closing stdin after sending makes the stdio server exit, which reproduces a fake `-32000 Connection closed` on a healthy server (observed with a `honcho-profile` call).

Client-schema note (opencode ≥1.18 `McpLocalConfig`): `command` is ONE array holding cmd + args, there is no `args` key (`additionalProperties:false` rejects it), and the CLI validator also wants `enabled`. Wrong form → `Expected array, got "...python.exe" mcp.<name>.command` + `Missing key mcp.<name>.enabled`.

### "MCP server 'X' requires HTTP transport but mcp.client.streamable_http is not available"

Your `mcp` package version doesn't include HTTP client support. Upgrade:

```bash
pip install --upgrade mcp
```

### `hermes mcp test` succeeds but gateway logs show connection failure

The gateway initializes MCP connections in a sequenced startup phase with per-server timeouts. If a server is slow to start (common with npx first-run), the gateway may time out and park it while `hermes mcp test` (which has a longer default timeout) succeeds. This does NOT mean the server is broken — it means the gateway's connect_timeout was too tight for that server's startup latency.

**Diagnostic**: Run `hermes mcp test <name>` independently. If it shows `✓ Connected` and `✓ Tools discovered: N`, the server works and the config is correct. The issue is only the connect_timeout setting.

**Fix**: Increase `connect_timeout` in the server's config (15-30s for npx servers on first run). Then restart the gateway so it retries the connection with the new timeout.

### Custom MCP bridge returns `inputSchema` validation error

When writing a custom MCP server or bridge in Python, the MCP SDK's `Tool` pydantic model expects the field name **`inputSchema`** (camelCase), not `input_schema` (snake_case):

```python
# WRONG — pydantic validation fails with "Field required"
{
    "name": "my_tool",
    "input_schema": {"type": "object", ...}  # ❌
}

# CORRECT — pydantic accepts
{
    "name": "my_tool",
    "description": "...",
    "inputSchema": {"type": "object", ...}  # ✅
}
```

The error message in the Hermes gateway log looks like:
```
2 validation errors for ListToolsResult
tools.0.inputSchema
  Field required [type=missing, ...]
```

This applies to ANY MCP server returning tool definitions — the spec uses `inputSchema`, not `input_schema`. Fix the tool definition in your server code, restart, and verify with `hermes mcp test`.

### Nested mcpServers structure breaks MCP discovery

A common config mistake: placing `mcpServers` (with capital S) nested inside an `mcp_servers` entry. This happens when a config snippet from another tool (Claude Code, VS Code) is copied directly into Hermes config. The wrong structure looks like:

```yaml
# WRONG -- nested mcpServers inside mcp_servers
mcp_servers:
  Chrome DevTools MCP:
    mcpServers:
      chrome-devtools:
        command: npx
        args: ["-y", "chrome-devtools-mcp@latest"]
```

Symptom: `hermes mcp list` shows transport as `?` and tools may not be discovered. Fix: flatten to a single level under `mcp_servers`:

```yaml
# RIGHT -- flat structure
mcp_servers:
  chrome-devtools:
    command: npx
    args: ["-y", "chrome-devtools-mcp@latest", "--autoConnect"]
    enabled: true
```

Each entry under `mcp_servers` must be a server name directly mapping to `{command, args, env, ...}`. No intermediate `mcpServers` nesting.

### `hermes mcp add` connection failure -- saving config anyway

When adding an MCP server whose package requires a network download (e.g., `npx -y chrome-devtools-mcp@latest`) and the npm registry is unreachable, `hermes mcp add` will time out on the connection test and prompt:

```
Save config anyway (you can test later)? [y/N]:
```

Pipe `echo "y" |` to auto-accept and save the disabled config entry:

```bash
echo "y" | hermes mcp add chrome-devtools --command npx --connect-timeout 3 --args -y chrome-devtools-mcp@latest --autoConnect
```

The server is saved as `enabled: false`. To enable it after fixing the connectivity issue, edit the config via Python:

```python
import yaml
config_path = r"C:\Users\<user>\AppData\Local\hermes\config.yaml"
with open(config_path) as f: config = yaml.safe_load(f)
config["mcp_servers"]["chrome-devtools"]["enabled"] = True
with open(config_path, "w") as f: yaml.dump(config, f)
```

### Tools not appearing

- Check that the server is listed under `mcp_servers` (not `mcp` or `servers`)
- Ensure the YAML indentation is correct
- Look at Hermes Agent startup logs for connection messages
- Tool names are prefixed with `mcp_{server}_{tool}` -- look for that pattern
- On Windows, verify config at `C:\Users\<user>\AppData\Local\hermes\config.yaml` (not `~/.hermes/`)

### `hermes mcp add --env` not storing all variables

The `hermes mcp add` CLI sometimes fails to persist all `--env` variables to the config file. After adding a server, always verify:

```bash
hermes mcp list                    # Should show ✓ enabled
grep -A 10 <name> ~/.hermes/config.yaml   # Check env block has all keys
```

If variables are missing, edit the config directly:
```bash
hermes config edit                 # Opens config.yaml in $EDITOR
# Or on Windows, find it at:
hermes config path
```

Fix via Python if needed:
```python
import yaml
config_path = "/path/to/config.yaml"  # from `hermes config path`
with open(config_path) as f: config = yaml.safe_load(f)
config["mcp_servers"]["<name>"]["env"] = {"KEY": "value", ...}
config["mcp_servers"]["<name>"]["enabled"] = True
with open(config_path, "w") as f: yaml.dump(config, f)
```

**Windows path:** `C:\Users\<user>\AppData\Local\hermes\config.yaml` (NOT `~/.hermes/`)

### MCP tools discovered but not appearing in agent context

`hermes mcp test` may report tools discovered, but the tools don't appear as callable functions in the current conversation. This happens when:

1. **Server was just added** — the current agent process was started before the MCP server was configured. MCP tools are discovered at startup, not dynamically loaded mid-session.
2. **Toolset not enabled** — the `mcp` toolset must be enabled for the platform. Check with `hermes tools list` and enable with `hermes tools enable mcp`.
3. **Session needs reset** — after adding/configuring MCP servers, start a fresh session (`/reset` in chat, or new `hermes` invocation).

**Workaround:** Use REST API directly via curl while troubleshooting:
```bash
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-SECRET: $SECRET" \
  https://paper-api.alpaca.markets/v2/account | python -m json.tool
```

**Verify MCP tools are actually registered:**
```bash
hermes mcp list        # Should show ✓ enabled with tool count
hermes mcp test <name> # Should show "Tools discovered: N"
```

If tools show in `mcp list` but not in conversation, the issue is toolset enablement or session age — restart Hermes.

### Connection keeps dropping

The client retries up to 5 times with exponential backoff (1s, 2s, 4s, 8s, 16s, capped at 60s). If the server is fundamentally unreachable, it gives up after 5 attempts. Check the server process and network connectivity.

## Examples

### Time Server (uvx)

```yaml
mcp_servers:
  time:
    command: "uvx"
    args: ["mcp-server-time"]
```

Registers tools like `mcp_time_get_current_time`.

### Time Server (uvx) — Verified Working 2026-06-27

```yaml
mcp_servers:
  mcp-time:
    command: "uvx"
    args: ["mcp-server-time"]
```

Registers tools `mcp_time_get_current_time` and `mcp_time_convert_time`. Both accept IANA timezone names (e.g. `America/New_York`, `America/Chicago`).

Install via CLI:
```bash
echo "y" | hermes mcp add mcp-time --command uvx --args mcp-server-time
```

After install, the server appears in `hermes mcp list` as `mcp-time` with `✓ enabled`.

**Usage in trading context:**
```
mcp_time_get_current_time(timezone="America/New_York")  # ET for market sessions
mcp_time_get_current_time(timezone="America/Chicago")    # CT for user timezone
mcp_time_convert_time(source_timezone="America/New_York", target_timezone="America/Chicago", time="2026-06-27T16:30:00")
```

### Filesystem Server (npx)

```yaml
mcp_servers:
  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/home/user/documents"]
    timeout: 30
```

Registers tools like `mcp_filesystem_read_file`, `mcp_filesystem_write_file`, `mcp_filesystem_list_directory`.

### GitHub Server with Authentication

```yaml
mcp_servers:
  github:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-github"]
    env:
      GITHUB_PERSONAL_ACCESS_TOKEN: "ghp_xxxxxxxxxxxxxxxxxxxx"
    timeout: 60
```

Registers tools like `mcp_github_list_issues`, `mcp_github_create_pull_request`, etc.

### Remote HTTP Server

```yaml
mcp_servers:
  company_api:
    url: "https://mcp.mycompany.com/v1/mcp"
    headers:
      Authorization: "Bearer sk-xxxxxxxxxxxxxxxxxxxx"
      X-Team-Id: "engineering"
    timeout: 180
    connect_timeout: 30
```

### Multiple Servers

```yaml
mcp_servers:
  time:
    command: "uvx"
    args: ["mcp-server-time"]

  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]

  github:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-github"]
    env:
      GITHUB_PERSONAL_ACCESS_TOKEN: "ghp_xxxxxxxxxxxxxxxxxxxx"

  company_api:
    url: "https://mcp.internal.company.com/mcp"
    headers:
      Authorization: "Bearer sk-xxxxxxxxxxxxxxxxxxxx"
    timeout: 300
```

All tools from all servers are registered and available simultaneously. Each server's tools are prefixed with its name to avoid collisions.

## Sampling (Server-Initiated LLM Requests)

Hermes supports MCP's `sampling/createMessage` capability — MCP servers can request LLM completions through the agent during tool execution. This enables agent-in-the-loop workflows (data analysis, content generation, decision-making).

Sampling is **enabled by default**. Configure per server:

```yaml
mcp_servers:
  my_server:
    command: "npx"
    args: ["-y", "my-mcp-server"]
    sampling:
      enabled: true           # default: true
      model: "gemini-3-flash" # model override (optional)
      max_tokens_cap: 4096    # max tokens per request
      timeout: 30             # LLM call timeout (seconds)
      max_rpm: 10             # max requests per minute
      allowed_models: []      # model whitelist (empty = all)
      max_tool_rounds: 5      # tool loop limit (0 = disable)
      log_level: "info"       # audit verbosity
```

Servers can also include `tools` in sampling requests for multi-turn tool-augmented workflows. The `max_tool_rounds` config prevents infinite tool loops. Per-server audit metrics (requests, errors, tokens, tool use count) are tracked via `get_mcp_status()`.

Disable sampling for untrusted servers with `sampling: { enabled: false }`.

## Notes

- MCP tools are called synchronously from the agent's perspective but run asynchronously on a dedicated background event loop
- Tool results are returned as JSON with either `{"result": "..."}` or `{"error": "..."}`
- The native MCP client is independent of `mcporter` -- you can use both simultaneously
- Server connections are persistent and shared across all conversations in the same agent process
- Adding or removing servers requires restarting the agent (no hot-reload currently)
