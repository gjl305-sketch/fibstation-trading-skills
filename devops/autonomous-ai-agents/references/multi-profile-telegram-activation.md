# Multi-Profile Telegram Bot Activation

## Context
Hermes runs multiple gateway profiles (default, hermes-trading, moomoo, cloudforge, alpaca-crypto, jarvis), each potentially owning a Telegram bot. With `gateway.multiplex_profiles: true` in config.yaml, a single gateway process serves all profiles. When a user provides new bot tokens, they must be wired into each profile's config.yaml and the gateway restarted.

## Activation Workflow

### Step 1: Audit Current Token State

Check every profile for `telegram` section:

```bash
for f in /c/Users/germi/AppData/Local/hermes/profiles/*/config.yaml; do
  echo "=== $f ==="
  grep -A4 'telegram:' "$f" | grep 'token'
done
```

Token may live in config.yaml (main field) OR .env (TELEGRAM_BOT_TOKEN env var override). Check both:

```bash
for f in /c/Users/germi/AppData/Local/hermes/profiles/*/.env; do
  tok=$(grep -c "TELEGRAM_BOT_TOKEN=" "$f" 2>/dev/null)
  echo "$f: token_set=$tok"
done
```

### Step 2: Wire Tokens into Config

Use `patch()` to replace placeholders. Common patterns:

- `token: NEED_BOT_CREATE` → replace with real token
- No `telegram:` section at all → add the block under `mcp_servers:` or at root level

**Config format for each profile:**
```yaml
telegram:
  token: "1234567890:ABCdefGHIjklmNOPqrstUVwxyz"
  allowed_chats: ''
  channel_prompts: {}
  extra:
    rich_messages: true
```

For profiles that also need `.env` wiring:
```
TELEGRAM_BOT_TOKEN=1234567890:ABCdef...
TELEGRAM_ALLOWED_USERS=8219703246
TELEGRAM_HOME_CHANNEL=8219703246
```

### Step 3: Restart Gateway

The gateway must be stopped and started to pick up new tokens:

```bash
# Stop cleanly
/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/hermes gateway stop

# Start fresh
/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/hermes gateway start
```

On Windows, the gateway respawns via Task Scheduler if killed — use `gateway stop` first to drain cleanly. Verify PID changed:

```bash
tasklist | grep pythonw
```

### Step 4: Verify

Two verification paths:

**Test send** — sends to the home channel of the default profile:
```bash
/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/hermes send -t telegram "Test message"
```

**Dashboard** — check agents endpoint shows all profiles online:
```bash
curl -s http://127.0.0.1:8767/api/agents
```

## Pitfalls

### Dashboard Zombie Connections
After killing stale dashboard processes, port 8767 may show zombie LISTENING entries from old PIDs that won't die. On MSYS bash, single-slash taskkill fails:

```bash
# WRONG — MSYS interprets /F as a file path
taskkill /F /PID 1234

# RIGHT — double-slash escapes MSYS path handling
taskkill //F //PID 1234
```

After killing, verify port is fully free before restarting:

```bash
netstat -ano | grep ':8767 ' | grep LISTENING
```

If still listening, the PID may have spawned another copy. Kill all matching PIDs in a loop.

### Gateway Already Running
`hermes gateway start` when a gateway is already running prints "Gateway already running" and exits. The old gateway may still have the old config. Always stop first:

```bash
hermes gateway stop  # drains cleanly
hermes gateway start  # fresh with new config
```

### Token Source Priority
Config.yaml `telegram.token` takes priority over `.env` `TELEGRAM_BOT_TOKEN`. If both are set, the config.yaml value wins. If config.yaml is missing the token, the `.env` value is NOT used as fallback — the bot won't connect. Always set the token in config.yaml.

### No Dashboard Health Response After Restart
After gateway restart, the dashboard's `/api/agents` endpoint may time out for 30-60s while connections re-establish. Retry after a few seconds. The dashboard's `/api/health` endpoint is faster (returns immediately).
