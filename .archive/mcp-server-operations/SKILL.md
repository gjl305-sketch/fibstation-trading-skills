---
name: mcp-server-operations
description: Operate MCP servers - version-pin fixes, snyk scan, config.
---

# MCP Server Operations

Class-level troubleshooting and verification for MCP servers (stdio/local and
remote), especially the version-conflict and security-scanning patterns that
recur. Use when an MCP server fails to load, when running a security scan, or
when wiring MCP servers into Hermes.

## Pitfall 1 — uvx stdio MCP servers break on unpinned mcp-SDK version drift

`uvx mcp-...` (unpinned) resolves the **latest** `mcp` Python SDK. When that SDK
introduces a breaking rename, older server packages that still import the old
name crash on launch with an `ImportError` at startup.

Real case (2026-08-04): `mcp` 2.0.0 renamed `McpError` → `MCPError`, but
`mcp-server-time` still does `from mcp.shared.exceptions import McpError` →
`ImportError: cannot import name 'McpError'` on every launch.

**Symptoms:** the MCP server never appears in `hermes mcp ls` / tool list, or
the tool call returns an ImportError mentioning `mcp.shared.exceptions`.

**Fix — pin the SDK below the breaking line:**
```bash
# verify the crash and the fix
uvx mcp-server-time < /dev/null                 # crashes
uvx --with "mcp<2.0.0" mcp-server-time < /dev/null   # boots clean (no traceback)
```
Then set the args in the Hermes config so the wrapper carries the pin:
```
hermes config set mcp.servers.mcp-time.args '["--with", "mcp<2.0.0", "mcp-server-time"]'
```
Boot-check with `timeout 60 uvx --with "mcp<2.0.0" mcp-server-time < /dev/null` —
no traceback = clean.

**How the version was diagnosed:** instead of guessing, fetch the package
requires_dist from PyPI (`https://pypi.org/pypi/<pkg>/json`) and the affected
`mcp/shared/exceptions.py` per SDK version to confirm which SDK version has the
old symbol. Boundaries: `mcp` up to 1.x ships `McpError`; 2.0.0 is where it
becomes `MCPError`.

## Pitfall 2 — Hermes config.yaml is guarded; use `hermes config set`

You cannot `patch`/edit `C:\Users\germi\AppData\Local\hermes\config.yaml`
directly — the agent is refused ("security-sensitive configuration").
Any config mutation goes through the CLI:
```bash
hermes config set <dotted.key> '<json-array>'
hermes config get <dotted.key>
```
Note: `hermes mcp add/ls` manages only the `mcp_servers:` block (e.g.
blender/copilotkit/ruflo). The `mcp.servers:` native block (mcp-time,
alphavantage) is a different namespace — set its keys via `hermes config set`.

## Pitfall 3 — mcp-scan is now snyk-agent-scan, and it needs SNYK_TOKEN

The `mcp-scan` package was renamed to `snyk-agent-scan`. It refuses to run
without `SNYK_TOKEN` (get one from app.snyk.io/account).

```bash
export SNYK_TOKEN="..."   # or add SNYK_TOKEN=... to ~/.env (unredacted per user pref)
uvx snyk-agent-scan@latest --skills <path-to-skills-dir>
```

**It will NOT parse Hermes' config.yaml** for MCP servers — Hermes stores them
under a non-standard `mcp.servers:` key with a JSON-string `args`, which the
scanner reports as "no mcp servers or skills found". The `--skills
<dir>` mode is the useful half — it scans SKILL.md files for prompt injection,
malicious URL fetch (W012), and data-exfiltration patterns (E006).

Scanner finding vocabulary: **E006** (exfiltration/backdoor), **W012** (remote
URL / npx@latest / live-docs fetch that controls agent prompts), **W011**
(third-party free-text ingestion → indirect injection). Not every "High" is
malware — live-docs fetches and npx are legit patterns; verify intent on E006 /
yuanbao-style auto-send skills before trusting them.

## Pitfall 4 — adding a remote/stdio MCP via `hermes mcp add` is interactive

`hermes mcp add <name> --url <u> --command <c> --args ...` connects, discovers
tools, then **prompts** `Enable all N tools? [Y/n/select]` and (for remote)
`Does this server require authentication? [Y/n]` and `Save config anyway?`.
In a non-interactive shell this hangs or returns "Cancelled." even when the
connection itself **succeeded**. Pipe the expected answers:

```bash
# remote HTTP MCP, no auth: answer n (auth), y (save)
printf "y\nn\ny\n" | hermes mcp add alphavantage --url "https://host/mcp?apikey=..." 
```

The answers map to the prompt sequence in order (overwrite? → auth? → save?).
The tool-discovery output (`Connecting... ✓ Connected! Found N tool(s)`) prints
even when the subsequent prompt cancels — don't mistake that for a completed
save. Only `✓ Saved '<name>' to config (N/N tools enabled)` means done, and
it prints **"Start a new session to use these tools"** — they load on the next
session/gateway restart, not the current one.

## Pitfall 5 — remote MCP auth: try the key as a URL query param before header/OAuth

For a remote HTTP MCP whose provider gives an API key, the fastest reliable
auth is **the key in the URL query string** (`?apikey=...`), which the
`hermes mcp add` connection probe accepts directly. Header auth
(`--auth header`) and OAuth (`--auth oauth`) both drag into interactive flows
that fail in a non-interactive shell, and header the prompt mangles piped
input.

Real case (2026-08-04): AlphaVantage MCP at `https://mcp.alphavantage.co/mcp`
returned `401 Unauthorized` on connect until the key was appended as
`?apikey=<KEY>`. That connected instantly and discovered **131 tools**
(individual `TIME_SERIES_*`, `TOP_GAINERS_LOSERS`, `NEWS_SENTIMENT`, all the
`*` technical indicators, options, FX, crypto, macro). The earlier
`README`/homepage claim of "OAuth" was wrong for the actual server; the query
param is what worked.

Note: 131 tools is heavy on context (tool schemas load into every prompt). If
it bloats a session, prune with `hermes mcp configure <name>` to a subset.

## Pitfall 7 — Cloudflare MCP servers use `hermes config set`, not `hermes mcp add`

The `hermes mcp add` command is interactive — it prompts for auth, tool enablement, and save confirmation. For remote HTTP MCPs like Cloudflare's 5 servers, this hangs in non-interactive shells. Use `hermes config set` instead:

```bash
# Register all 5 Cloudflare MCP servers (root config)
hermes config set mcp_servers.cloudflare.url https://mcp.cloudflare.com/mcp
hermes config set mcp_servers.cloudflare.enabled true
hermes config set mcp_servers.cloudflare-docs.url https://docs.mcp.cloudflare.com/mcp
hermes config set mcp_servers.cloudflare-docs.enabled true
hermes config set mcp_servers.cloudflare-bindings.url https://bindings.mcp.cloudflare.com/mcp
hermes config set mcp_servers.cloudflare-bindings.enabled true
hermes config set mcp_servers.cloudflare-builds.url https://builds.mcp.cloudflare.com/mcp
hermes config set mcp_servers.cloudflare-builds.enabled true
hermes config set mcp_servers.cloudflare-observability.url https://observability.mcp.cloudflare.com/mcp
hermes config set mcp_servers.cloudflare-observability.enabled true
```

Then restart the gateway: `hermes gateway restart`.

**Cloudflare MCP auth note:** `cloudflare-docs` is public (no auth). The other 4 use OAuth — it triggers automatically on first Cloudflare tool use. Do NOT add `Authorization: Bearer` headers; they block the OAuth flow.

**Profile-level setup:** Each profile's `config.yaml` has its own `mcp_servers:` block. The `hermes-trading` profile had Cloudflare MCPs pre-configured but disabled with stale `Authorization: Bearer ${MCP_...KEY}` headers. Clean those up with `hermes config set` per profile, then enable.

**Verification:**
```bash
hermes mcp list | grep cloudflare
# All 5 should show ✓ enabled
```

## Pitfall 6 — some "MCP" names are phantom Python modules; the real server is remote

Not every configured MCP maps to a Python package the `-m` target can run.
Before assuming `python -m <x>_mcp` is valid, check whether `<x>` is actually a
*framework* with an MCP **server** you must point at a URL.

Real case (2026-08-04): the Hermes `copilotkit` MCP was configured as
`command: python, args: [-m, copilotkit_mcp]`. That **module does not exist** —
the PyPI `copilotkit` package is a JS/agent *framework* (LangGraph/CrewAI/A2UI
integrations) with no standalone `copilotkit_mcp` CLI entrypoint. The server
errored "No module named copilotkit_mcp" → `hermes mcp test copilotkit` →
"Connection closed". The fix was pointing it at the real hosted docs server:

```bash
printf "y\nn\ny\n" | hermes mcp add copilotkit --url "https://mcp.copilotkit.ai/mcp"
# → 7 tools: search-docs, search-code, search-ag-ui-docs/code, explore-docs/code, submit-feedback
```

Verify the endpoint returns serverInfo:
```bash
curl -s -X POST "https://mcp.copilotkit.ai/mcp" -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}'
# → {"result":{"serverInfo":{"name":"copilotkit-docs-mcp"}}}
```

**Generalize the check**: for any `command: python ... -m <x>_mcp`, confirm the
module exists before relying on it (`python -c "import <x>_mcp"`), or check PyPI
`requires_dist`/wheel contents for an actual CLI entrypoint. If it's a phantom,
look for the framework's hosted MCP endpoint instead.

## References
- `references/mcp-server-time-2026-08.md` — full reproduction of the
  mcp 2.0.0 McpError break + fix transcript.
- `references/mcp-add-hermes-2026-08.md` — worked path for `hermes mcp add`
  (interactive piping), AlphaVantage API-key-in-URL fix, dup cleanup, and
  gateway-restart-from-outside procedure.
