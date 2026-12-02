# Buzz Desktop (Tauri) Launch on Windows

Full workflow for launching the Buzz Desktop Tauri app on Windows (no Hermit support).

## Prerequisites

| Tool | Install Method | Verify |
|------|---------------|--------|
| Rust 1.88+ | `rustup-init.exe` | `rustc --version` |
| pnpm 10+ | `npm install -g pnpm@11.4.0` | `pnpm --version` |
| just 1.46+ | `cargo install just` | `just --version` |
| cmake | `pip install cmake` | `cmake --version` |
| Docker Desktop | Official installer | `docker ps` |

## Windows PATH Setup (Critical)

MSYS bash does **not** put `%APPDATA%\npm` on PATH automatically. npm global CLIs (pnpm, etc.) install there as `.cmd` shims. Access them via:

```bash
export PATH="$(cygpath -u "$APPDATA")/npm:$PATH"
which pnpm   # /c/Users/.../AppData/Roaming/npm/pnpm
```

Using `$APPDATA` directly (with backslashes) or `$USERPROFILE/AppData/Roaming` in PATH causes MSYS path mangling (e.g. `\U` becomes `\u` escape). Always use `cygpath -u` to convert Windows paths to MSYS form.

## Launch Workflow

### 1. Docker Services (Postgres + Redis + MinIO)

The `just dev` recipe starts services via `docker compose up -d`, but you can start them directly:

```bash
cd /c/Users/germi/buzz
docker compose up -d          # postgres, redis, minio, keycloak, prometheus
# Verify:
docker ps --filter name=buzz --format "table {{.Names}}\t{{.Status}}"
```

Wait for `buzz-postgres` and `buzz-redis` to show `(healthy)`.

### 2. Database Migration + Seed

```bash
cd /c/Users/germi/buzz
export PATH="$(cygpath -u "$APPDATA")/npm:/c/Users/germi/.cargo/bin:$PATH"
cargo run -p buzz-admin -- migrate   # runs SQL migrations
./scripts/seed-local-community.sh    # seeds host: localhost:3000, 127.0.0.1, etc.
```

### 3. Build Sidecar Binaries

```bash
cargo build -p buzz-cli -p buzz-acp -p buzz-agent -p buzz-dev-mcp -p git-credential-nostr -p buzz-relay
```

First build: ~18 minutes (compiling tokio, rustls, nostr, sqlx, etc.).  
Cached rebuilds: 1-5 minutes.

Copy binaries to Tauri sidecar directory:

```bash
TARGET=$(rustc -vV | sed -n 's|host: ||p')
for bin in buzz-acp buzz-agent buzz-dev-mcp buzz git-credential-nostr; do
  cp "target/debug/${bin}.exe" "desktop/src-tauri/binaries/${bin}-${TARGET}.exe"
done
```

Also create placeholder stubs (Tauri validates `externalBin` at compile time):

```bash
mkdir -p desktop/src-tauri/binaries
SIDECARS=(buzz-acp buzz-agent buzz-dev-mcp git-credential-nostr buzz)
for bin in "${SIDECARS[@]}"; do
  touch "desktop/src-tauri/binaries/${bin}-${TARGET}"
done
```

### 4. Start Native Relay

```bash
./target/debug/buzz-relay &
# Wait for health check:
for i in $(seq 1 30); do
  if curl --silent --fail --max-time 1 "http://127.0.0.1:8080/_readiness" >/dev/null; then
    echo "Relay ready"
    break
  fi
  sleep 1
done
```

Expected log lines on success:
```
NIP-PL push matcher and delivery worker started
Ephemeral channel reaper started
NIP-ER reminder scheduler started
Health probe listener started  port=8080
buzz-relay TCP listening  addr=0.0.0.0:3000
```

### 5. Windows Defender Firewall (First Run Only)

The first time `buzz-relay.exe` starts, Windows Defender prompts:  
**"Windows Defender Firewall has blocked some features of buzz-relay"**  
Click **"Allow access"** — the relay needs network access for WebSocket connections.

If missed, the relay runs but clients can't connect (firewall blocks ws:// traffic).

### 6. Start Vite Frontend Dev Server

```bash
cd /c/Users/germi/buzz/desktop
source ../scripts/instance-env.sh   # exports BUZZ_VITE_PORT, BUZZ_RELAY_URL, etc.
pnpm exec vite --port "$BUZZ_VITE_PORT" --strictPort
```

Expected output: `VITE v8.0+ ready in ~5s → http://localhost:{PORT}`

### 7. Launch Tauri Desktop App

The `beforeDevCommand` in Tauri config (`exec ./node_modules/.bin/vite`) uses `exec` which is a bash builtin — **it does not work on Windows cmd.exe**. Tauri runs beforeDevCommand via cmd, so `exec` fails with:
```
'exec' is not recognized as an internal or external command
```

**Fix:** Start Vite separately (step 6), then launch Tauri with an overridden config that has an empty beforeDevCommand:

```bash
cd /c/Users/germi/buzz/desktop
export PATH="$(cygpath -u "$APPDATA")/npm:/c/Users/germi/.cargo/bin:$PATH"
export BUZZ_RELAY_URL="ws://localhost:3000"
BUZZ_TAURI_CONFIG='{"build":{"devUrl":"http://localhost:'$VITE_PORT'","beforeDevCommand":""},"identifier":"xyz.block.buzz.app.dev","productName":"Buzz Dev"}'
pnpm exec tauri dev --config "$BUZZ_TAURI_CONFIG"
```

### 8. Model Downloads (First Launch Only)

On first Tauri dev launch, the app downloads TTS/STT models from HuggingFace (~56MB total):
- `mimi_encoder.onnx` (~38MB)
- `text_conditioner.onnx` (~16MB)
- `parakeet-tdt-ctc-110m-en` (STT model)
- LICENSE + reference_sample.wav (<1MB)

Cached at `~/.buzz/models/` for subsequent launches.

## Verification

```
┌──────────────────────────────┐
│ Relay      localhost:3000   │ ✓ TCP listening
│ Vite       localhost:{PORT} │ ✓ ready in ~5s
│ Desktop    Tauri webview    │ ✓ identity screen displayed
│ PostgreSQL :5432            │ ✓ healthy
│ Redis      :6379            │ ✓ healthy
└──────────────────────────────┘
```

## Pitfalls

| Issue | Symptom | Fix |
|-------|---------|-----|
| `exec` not recognized | beforeDevCommand fails | Start Vite separately, override config |
| Port 3000 in use by WSL | relay says port in use | `netstat -ano\|findstr :3000` — kill stale relay or wslrelay |
| cmake not found | audiopus_sys build fails | `pip install cmake` |
| Hermit bootstraps Linux binary | `/pkg/hermit@stable/hermit: No such file` | Skip Hermit, install tools directly |
| npm global PATH missing | `pnpm: command not found` | `export PATH="$(cygpath -u "$APPDATA")/npm:$PATH"` |
| Firewall blocks relay | relay runs but clients can't connect | Approve Windows Defender popup |
| Cargo piped output | `cargo build 2>&1\|grep` shows no errors | Use background process + `notify_on_complete` |
