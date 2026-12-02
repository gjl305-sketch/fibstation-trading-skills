# 2026-08-05 — Honcho cloud migration + Buzz install detail

## Honcho: local → cloud migration (Hermes + Codex + Claude)

Context: user had local Honcho (Docker germi-* on localhost:8000) and $100 in
Honcho cloud credits. Migrated everything to cloud (api.honcho.dev).

Keys found (both valid cloud keys, hch-v3- prefix, 71 chars):
- ~/AppData/Local/hermes/honcho.json apiKey = ...qwhp (Hermes's own)
- AppData/Local/hermes/.env HONCHO_API_KEY = ...efia (used by codex MCP +
  shared ~/.honcho/config.json)

Changes made:
1. honcho.json (Hermes): set root `environment` = "production", root `baseUrl`
   = "" (empty → SDK resolves to api.honcho.dev), `backupUrl` = "". Set EVERY
   hosts.* block environment = "production" and dropped any host baseUrl. This
   is REQUIRED — host blocks override root, a root-only change leaves hosts on
   local. Backup: honcho.json.local-backup-<ts>.
2. ~/.honcho/config.json (shared Codex+Claude+any integration): `endpoint` =
   {"environment": "production"}, dropped `baseUrl`, ensured `apiKey` = cloud
   key. peerName = "germ".
3. Codex MCP (~/.codex/config.toml): already pointed at mcp.honcho.dev (cloud)
   with the efia key — this is the ONLY part that's inherently cloud even when
   "local" (local Honcho has no /mcp endpoint).

Notes:
- Local Honcho stays running as fallback/backup; migration took effect on next
  session start for Hermes config.
- The claude-honcho plugin and codex-honcho MCP tool hit cloud (mcp.honcho.dev)
  regardless; only the session-memory hooks honor ~/.honcho/config.json endpoint.

## Cloud verification (real, not guessed)
POST https://api.honcho.dev/v3/workspaces/hermes/sessions with body
{"id": "<uuid>", "peer_ids": ["germ","hermes"]} + Bearer key:
- 201 = session created (auth + workspace valid). Confirmed for efia key.
- POST .../sessions/<id>/messages {"messages":[{"peer_id":"germ","content":"..."}]}
  → 201 stored, token_count present. Confirmed.
- 405 on GET/POST wrong path = auth passed, wrong method. 401 = bad key.
  422 = auth OK, body validation. 404 on /derive = endpoint name differs.

## Installed tool versions (for-id tracking)
- codex-honcho: npm -g @honcho-ai/codex-honcho
- claude-code CLI: @anthropic-ai/claude-code (2.1.222)
- claude-honcho plugin: 0.2.11 from plastic-labs/claude-honcho marketplace
- buzz-cli: block/buzz crates/buzz-cli, cargo install (release, 8m18s) →
  ~/.cargo/bin/buzz.exe
- Buzz ACP adapters: @agentclientprotocol/codex-acp, claude-agent-acp (npm)
- Toolchains added: Rust 1.97 (rustup, msvc host), Bun 1.3.14
- Buzz relay: ghcr.io/block/buzz:main + postgres:17-alpine + redis:7-alpine +
  minio, project name buzz-prod, ws://127.0.0.1:3000

## Blocks / errors and their fixes
- curl | bash (rustup, bun) → "client returned ERROR on write of 4113 bytes".
  Fix: `curl -fsSL -o <file>` then run/unzip. This box fails the pipe path.
- claude plugin install → "Cannot find module C:\Users\germi.claudehelpers
  hook-handler.cjs" — broken pre-existing helper hook (missing \ separator),
  NON-BLOCKING: the honcho plugin still installed+enabled. Not caused by install.
- "codex-honcho: command not found" / "claude: command not found" in git-bash —
  npm .cmd shims live in %APPDATA%\npm, not on bash PATH. Call by full path.
- secrets via `openssl rand -hex <n>` for CHANGED passwords/keys in buzz .env.
