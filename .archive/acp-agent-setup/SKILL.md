---
name: acp-agent-setup
description: Set up ACP agent runtimes and Buzz desktop on Windows.
metadata:
  hermes:
    tags: [acp, agents, buzz, multi-agent, windows, setup]
---

# ACP Agent Setup (Windows)

The Agent Communication Protocol (ACP) is the protocol used by Buzz, Codex,
Claude Code, Goose, and other agents to communicate. This skill covers setting
up the ACP infrastructure on Windows — launching the Buzz Tauri desktop stack,
registering managed agents, installing ACP bridges, and creating collaboration
channels.

## Launching the Buzz Dev Stack

The Tauri dev flow has three independent processes that must run as background
processes in this **exact order**:

1. Docker services (database, cache, object storage)
2. Native relay (port 3000)
3. Vite dev server (port 40318)
4. Tauri Desktop (depends on Vite + relay)

Do NOT use `just dev` as-is — its `beforeDevCommand` uses
`exec ./node_modules/.bin/vite` which fails on Windows. Instead, launch each
piece separately.

### Launch Order (Required)

```
Docker → Relay → Vite → Tauri Desktop
```

Each depends on the previous: Tauri Desktop won't start without Vite up, Vite
won't serve without the relay. Check each with a health probe before proceeding
to the next.

### Process Lifecycle

- All three processes (relay, Vite, Tauri) should be launched as **background**
  processes with `watch_patterns` for key signals.
- Tauri build takes **4–5 minutes** on first launch (cargo fetch + compile);
  subsequent launches are faster due to incremental compilation.
- **If the desktop process dies**: you must relaunch BOTH Vite and Tauri.
  The Vite server may also die when the Tauri process that holds a file watch
  exits. Always restart Vite first, then Tauri.
- **Watch pattern management**: The Tauri process emits many status lines
  ("buzz-desktop:", channel polls, keyring warnings). These will hit the
  rate-limiter after ~3 matches. Set `watch_patterns: ["Running", "buzz-desktop",
  "Finished", "error"]` and expect them to be rate-limited. The only actionable
  match is `error` — channel polls and keyring writes are normal noise.

### 1. Native Relay (no Docker)
```bash
cd /c/Users/germi/buzz
export PATH="$(cygpath -u "$APPDATA")/npm:/c/Users/germi/.cargo/bin:$PATH"
./target/debug/buzz-relay
```
- Listens on `0.0.0.0:3000` (Nostr relay), `:8080` (health), `:9102` (metrics)
- Health check: `curl http://127.0.0.1:8080/_readiness` → `{"status":"ready"}`

### 2. Vite Dev Server (direct — faster than sourcing instance-env.sh)

```bash
cd /c/Users/germi/buzz/desktop
export PATH="$(cygpath -u "$APPDATA")/npm:/c/Users/germi/.cargo/bin:$PATH"
BUZZ_VITE_PORT=40318 pnpm exec vite --port 40318 --strictPort
```

### 3. Tauri Desktop (patched config)

**`BUZZ_RELAY_URL=ws://localhost:3000` is REQUIRED** — without it the desktop
won't know where to find the relay and will show no channels.

```bash
cd /c/Users/germi/buzz/desktop
export PATH="$(cygpath -u "$APPDATA")/npm:/c/Users/germi/.cargo/bin:/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
export BUZZ_RELAY_URL="ws://localhost:3000"
BUZZ_TAURI_CONFIG='{"build":{"devUrl":"http://localhost:40318","beforeDevCommand":""},"identifier":"xyz.block.buzz.app.dev","productName":"Buzz Dev"}'
pnpm exec tauri dev --config "$BUZZ_TAURI_CONFIG"
```

### First Build Prerequisites
- **cmake**: Required by `audiopus_sys`. Install via `pip install cmake`.
- **ONNX models**: ~150MB downloaded on first build to `~/.buzz/models/`.
- **Sidecar binaries**: Compile and copy to `desktop/src-tauri/binaries/`:
  ```bash
  cargo build -p buzz-cli -p buzz-acp -p buzz-agent -p buzz-dev-mcp -p git-credential-nostr
  TARGET=$(rustc -vV | sed -n 's|host: ||p')
  for bin in buzz-acp buzz-agent buzz-dev-mcp buzz git-credential-nostr; do
    cp "target/debug/${bin}.exe" "desktop/src-tauri/binaries/${bin}-${TARGET}.exe"
  done
  ```

## Managed Agents Configuration

Desktop agents are configured in:
`%APPDATA%\\xyz.block.buzz.app.dev\\agents\\managed-agents.json`

### CRITICAL: Agents Must Be Started (Not Just Configured)

Configuring an agent in `managed-agents.json` only creates its **card** on the
Desktop Agents page. It does **not** launch the agent. To activate:

1. Navigate to the **Agents** page in Buzz Desktop
2. Click **"Start"** on the agent's card
3. The agent becomes available as a DM and can be added to channels

Until started, the agent shows as "Offline" and cannot receive or send messages.
User frustration signal: "it doesnt load" or "bro it doesnt load" = agents are
configured but not started. The fix is always clicking Start. There is no CLI
equivalent — the Desktop is the only way to start agents.

### Schema
```json
{
  "name": "AgentName",
  "display_name": "AgentName",
  "runtime": "codex",
  "acp_command": "codex-acp",
  "agent_command": "codex-acp",
  "model": "openrouter:deepseek/deepseek-v4-flash",
  "backend": {"type": "local"},
  "respond_to": "owner-only",
  "is_active": true,
  "is_builtin": false,
  "slug": "uuid-v4",
  "turn_timeout_seconds": 320,
  "parallelism": 10,
  "start_on_app_launch": false,
  "auto_restart_on_config_change": true
}
```

### Observed Working ACP Bridges
| Agent | runtime | acp_command | Binary Location |
|-------|---------|-------------|-----------------|
| Hermes (Harness default) | hermes | buzz-acp | Bundled sidecar |
| Codex | codex | codex-acp | `$APPDATA/npm/codex-acp` |
| Claude Code | claude | claude-agent-acp | `$APPDATA/npm/claude-agent-acp` |
| Goose | goose | goose acp | `~/.local/bin/goose` |
| Grok | grok | buzz-acp | `~/.grok/bin/grok` |
| Command Code | commandcode | buzz-acp | `$APPDATA/npm/commandcode` |
| VS Code | code | buzz-acp | VS Code bin/code |

### Pitfalls
- **Dedupe before writing**: The file accumulates duplicate entries after
  repeated edits. Keep one entry per agent name.
- **Draft-create requires auth tag**: `buzz agents draft-create` needs
  `BUZZ_AUTH_TAG` — not available from CLI. Use managed-agents.json directly.
- **Restart after edit**: Agent cards appear after Tauri dev restart.
- **Windows keyring too short for agent auth tags**: Windows credential manager
  has a 2560-char limit on attributes (UTF-16 encoded). Agent auth tags (which
  are long JSON arrays) fail with `keyring write: Attribute 'password encoded as
  UTF-16' is longer than platform limit of 2560 chars`, keeping inline. This
  happens **per agent with a long auth tag** on **every polling cycle** — it's
  not a one-time error. The desktop's `get_channels` polling runs every ~30-60s
  and re-triggers the keyring attempt each time, causing rapid log noise (10+
  lines per boot cycle). Rate-limiting the desktop process's watch patterns
  prevents this from flooding the session. Buzz falls back to **inline storage**
  gracefully — the agent still works. Non-fatal, safe to ignore. Common agents
  affected: any managed agent with auto-generated auth tags (Goose, Claude,
  Codex, Command Code, VS Code).
  See `references/keyring-write-failures.md` for full details.
- **Local relay channels ≠ community channels**: Channels created on the local
  relay (`http://localhost:3000`) are only visible in the Buzz Desktop when
  connected to the local relay. They do NOT appear in the quantum-nexus
  community or any other remote community. Remote community channels can only
  be created by a member of that community via the community's relay URL.
  Channel creation with a non-member nsec returns 403 `relay_membership_required`.

## Creating Channels via CLI
```bash
export BUZZ_PRIVATE_KEY="nsec1..."
export BUZZ_RELAY_URL="http://localhost:3000"

buzz channels create --name "channel-name" \
  --description "Purpose" --type stream --visibility open

buzz --format compact channels list
buzz messages send --channel <UUID> --content "Hello"
```

### Notes
- `--format` must come BEFORE the subcommand.
- Channel types: `stream` | `forum`. Visibility: `open` | `private`.
- Remote community relays return 403 unless nsec is a member.
- Exit codes: 0=ok, 1=input, 2=relay/network, 3=auth, 4=other, 5=write conflict.
- **`BUZZ_PRIVATE_KEY` vs `BUZZ_AUTH_TAG`**: `BUZZ_PRIVATE_KEY` (nsec or hex)
  is for regular CLI operations (channels, messages, users). `BUZZ_AUTH_TAG` is
  an additional auth token required ONLY for `buzz agents draft-create` and
  `draft-update` — these commands send encrypted drafts to the Desktop and
  cannot be used from CLI without it.
- **`BUZZ_RELAY_URL` format**: Use `http://localhost:3000` for the local relay
  (REST API). Use `ws://localhost:3000` for the WebSocket endpoint. The CLI
  defaults to `http://localhost:3000`.

## Installing Buzz Agent Skills from Repo

Skills in `block/buzz/.agents/skills/<name>/SKILL.md` are **symlinks** to
`desktop/src-tauri/src/managed_agents/<name>_skill.md`. When copying to
`~/.agents/skills/`, replace symlinks with actual content:

```bash
cp -r /c/Users/germi/buzz/.agents/skills/<name> /c/Users/germi/.agents/skills/
cp /c/Users/germi/buzz/desktop/src-tauri/src/managed_agents/<name>_skill.md \
  /c/Users/germi/.agents/skills/<name>/SKILL.md
```

## Production Deployment (Docker Compose + Pre-built Tauri)

When the user says "launch Buzz Desktop" and the dev flow (Vite + Tauri dev) is
already running or not needed, there's a second deployment path: the **pre-built
Tauri release binary** launched directly against the **Docker Compose relay stack**.

### Docker Compose Stack

All services run as Docker containers (not native relay):
```bash
cd /c/Users/germi/buzz
docker compose up -d  # 10 containers
```

| Container | Port | Notes |
|-----------|------|-------|
| buzz-prod-relay-1 | 3000 | Nostr relay WebSocket |
| buzz-postgres | 5432 | PostgreSQL database |
| buzz-redis | 6379 | Redis cache + pubsub |
| buzz-minio | 9000-9001 | S3-compatible object storage |
| buzz-adminer | 8082 | DB browser UI |
| buzz-keycloak | 8180 | Auth provider (may show unhealthy — non-blocking) |
| buzz-prometheus | 9090 | Metrics |
| buzz-prod-postgres-1 | - | Internal relay DB |
| buzz-prod-redis-1 | - | Internal relay Redis |
| buzz-prod-minio-1 | - | Internal relay Minio |

**Keycloak (8180) unhealthy is non-blocking**: Buzz Desktop can connect to the
relay even with Keycloak down. The desktop app does not require Keycloak for
basic relay connectivity (channels, messages, agents). Keycloak is only needed
for web-based SSO auth flows.

### Launching the Desktop App

The pre-built Tauri binary is at:
```
C:\Users\germi\buzz\desktop\src-tauri\binaries\buzz-x86_64-pc-windows-msvc.exe
```

Or the debug build:
```
C:\Users\germi\buzz\desktop\src-tauri\target\debug\buzz-desktop.exe
```

Launch with relay URL env var:
```bash
cd /c/Users/germi/buzz/desktop
BUZZ_RELAY_URL="ws://localhost:3000" "/c/Users/germi/buzz/desktop/src-tauri/target/debug/buzz-desktop.exe" --relay "http://localhost:3000"
```

The desktop app auto-discovers the relay at `ws://localhost:3000` from the
`BUZZ_RELAY_URL` env var. No Vite dev server needed — it loads the built-in
web view that connects to the relay's WebSocket.

### Canonical Launcher Script

`C:\Users\germi\Desktop\FiboStack-Buzz.vbs` is the user's startup script:

```vbscript
' FiboStack + Buzz + Docker silent launcher
shell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ""Start-Process 'C:\Program Files\Docker\Docker\Docker Desktop.exe' -WindowStyle Hidden""", 0, False
WScript.Sleep 10000
' Launch Fib Station
shell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & launcher & """ -NoBrowser", 0, False
WScript.Sleep 5000
' Launch Buzz desktop app
If fso.FileExists(buzzExe) Then
    shell.Run """" & buzzExe & """", 0, False
End If
```

### Desktop App Persistence

The Desktop app stores its state in:
```
%APPDATA%\xyz.block.buzz.app.dev\
  agents/managed-agents.json     — agent configurations
  agents/agent-pids/             — runtime PIDs
  agents/logs/                   — agent logs
  .window-state.json             — window dimensions
  identity.migrated              — identity migration flag (value "1" = migrated)
  EBWebView/                     — Chromium embedded web view cache
```

**16 agents** are pre-configured in managed-agents.json. At launch, the Desktop
app reads this file and creates agent cards. Agents must be manually started
via the Desktop UI (click "Start" on each agent card).

### Health Verification

```bash
# Relay connectivity
curl http://localhost:3000/health  → "ok"
curl http://localhost:8080/_readiness  → {"status":"ready"} (if native relay used)

# Desktop app process
ps aux | grep buzz-desktop  → should show PID

# Docker containers
docker ps --filter name=buzz  → all Up

# Managed agents
cat "$APPDATA/xyz.block.buzz.app.dev/agents/managed-agents.json" | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d), 'agents configured')"
```

### Pitfalls
- **No nsec in environment**: The Tauri desktop app does NOT use `BUZZ_PRIVATE_KEY`
  env var — it generates/manages its own identity internally. The CLI tool
  (`buzz.exe` in `.cargo/bin/` or `target/release/`) DOES require it. Don't confuse
  the two binaries.
- **Keyring write noise**: 10+ "keyring write failed" lines per boot cycle are
  normal (see references/keyring-write-failures.md). Non-fatal — agents work
  with inline storage.
- **Desktop binary vs CLI binary**: `buzz.exe` (root target) is the CLI that
  requires `--private-key`. `buzz-desktop.exe` or `buzz-x86_64-pc-windows-msvc.exe`
  (in src-tauri target) is the Tauri GUI that manages its own identity.