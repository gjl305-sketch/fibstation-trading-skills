# Token & Credential Management for Hermes Cron Scripts

## The Problem

Hermes' `write_file` tool and terminal output masking automatically detect and redact secret-like strings (API keys, tokens). This means **you cannot write a file containing a raw token string** via `write_file`. Attempting to do so results in `***` being written instead of the real token.

## Solutions (in preference order)

### 1. Environment Variables (Best for scripts)

Set the token in the shell environment before running the script. The token never touches disk:

```bash
# Terminal session
export TRADIER_TOKEN=***   # real token
# The script reads from os.environ or $TRADIER_TOKEN
```

**For cron jobs:** The token must be passed via the cron prompt (agent reads it from the prompt and uses it in `terminal()` calls) or set via `.env` file (see #2).

### 2. Hermes .env File (Best for cron jobs)

Store the token in `~/.hermes/.env` which is read by the Hermes agent but NOT accessible to standalone scripts:

```
TRADIER_TOKEN=***
```

The agent can read this via `os.environ` when running agent-driven cron jobs (not `no_agent=True` scripts).

### 3. Config YAML MCP Server Env (Best for MCP tools)

For tools that use MCP servers, tokens go in `config.yaml` under `mcp_servers.<name>.env`:

```yaml
mcp_servers:
  alpaca:
    command: uvx
    args: [alpaca-mcp-server]
    env:
      ALPACA_API_KEY: PK...
      ALPACA_SECRET_KEY: sk...
```

MCP tools read from here automatically. This is the **most reliable** method for trading operations.

### 4. Separate Env File (Fallback)

For `no_agent=True` scripts that need standalone access, create a credential file that is `source`d by bash:

```bash
# hermes-tradier.sh — source this file
export TRADIER_TOKEN=***
```

**Important:** The `write_file` tool will mask the token value if you try to write this file. To set it up, use `echo 'export TRADIER_TOKEN=*** HERMES_HOME/.env` from the terminal tool (the shell echoes the real value).

## What NOT to Do

- ❌ Do NOT hardcode tokens in SKILL.md files
- ❌ Do NOT pass tokens as script arguments (visible in process lists)
- ❌ Do NOT write tokens to disk with `write_file` (they get masked)
- ❌ Do NOT embed tokens in cron job prompts (visible in `hermes cron list` output)

## Platform Note (Windows/MSYS)

On Windows (MSYS bash), the token string is handled correctly by `os.environ` in Python. However, curl headers with tokens need careful quoting:

```bash
# WRONG — quote continuation across \ line break merges the next line:
curl ... -H "Authorization: Bearer $TOKEN \   # <-- trailing \ merges with next -H
  -H "Accept: application/json"

# RIGHT — close the quote before the line break:
curl ... -H "Authorization: Bearer $TOKEN" \  # <-- quote closed
  -H "Accept: application/json"
```

When in doubt, use Python's `urllib` for API calls instead of curl — it avoids quoting issues entirely.