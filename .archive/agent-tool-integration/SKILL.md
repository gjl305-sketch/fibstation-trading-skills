---
name: agent-tool-integration
description: Install agent tools (Honcho, Buzz) into Hermes/Codex/Claude.
---

# Agent-Tool Integration (Honcho, Buzz, MCP, ACP)

How to install and wire third-party agent tools — memory layers (Honcho),
collaboration relays (BlockBuzz), and agent harnesses (ACP/MCP) — into the
Hermes / Codex / Claude Code stack on Windows. Reuse for "install honcho to
codex and claude code", "install buzz", "add shared memory across my agents".

## Shared config file: ~/.honcho/config.json
Single file every Honcho integration (Codex, Claude Code, Cursor, Hermes
fallback) reads. Wiring strategy is set here:
- Local self-hosted → `"endpoint": {"environment": "local"}` → `http://localhost:8000/v3`
- Cloud → `"endpoint": {"environment": "production"}` → `https://api.honcho.dev`
- Key lives under `"apiKey"` (hch-…). peerName = your identity, shared so one
  memory follows you across tools.

## Hermes honcho.json (separate!)
Hermes reads its OWN `~/AppData/Local/hermes/honcho.json`, NOT ~/.honcho/config.json.
Each `hosts.*` block carries its own `environment` (local|production) which
OVERRIDES the root. To migrate Hermes to cloud you must set BOTH root `baseUrl`
to "" AND every host block's `environment` to "production" — a root-only change
silently keeps hosts on local. The honcho-ai SDK maps:
  `local` → http://localhost:8000, `production` → https://api.honcho.dev.
Local Honcho has no /mcp endpoint — interactive MCP search/chat tools only exist
on cloud (mcp.honcho.dev). Points side-channel data to cloud unless local.

## Install Honcho into Codex
```
npm install -g @honcho-ai/codex-honcho
"$APPDATA/npm/codex-honcho.cmd" install   # writes hooks + MCP + skill to ~/.codex
"$APPDATA/npm/codex-honcho.cmd" status
```
Preserves existing localEndpoint in ~/.honcho/config.json. MCP registration
points at cloud mcp.honcho.dev by default.

## Install Honcho into Claude Code (needs Bun)
```
npm install -g @anthropic-ai/claude-code
# bun: download the windows zip to a file, unzip to ~/.bun/bin/
claude plugin marketplace add plastic-labs/claude-honcho
claude plugin install honcho@honcho
claude plugin list            # confirm honcho@honcho Status: ✔ enabled
```
Plugin = 7 skills (briefing/config/interview/insights/setup/status) + 7 hooks,
~167 tok/session. Reads ~/.honcho/config.json so it targets local or cloud.

## Install Buzz (block/buzz) relay
Self-hostable Nostr hive-mind. On a box with Docker but no Rust/pnpm/just/Hermit,
use the Docker-compose production path — it skips the whole toolchain:
```
git clone --depth 1 https://github.com/block/buzz.git
cd buzz/deploy/compose
cp .env.example .env   # fill CHANGE_ME: relay keypair + secrets
docker run --rm --entrypoint /usr/local/bin/buzz-admin \
  ghcr.io/block/buzz:main generate-key   # gets RELAY_OWNER_PUBKEY + private key
# local open mode: BUZZ_REQUIRE_AUTH_TOKEN=false, BUZZ_REQUIRE_RELAY_MEMBERSHIP=false,
# RELAY_URL=ws://127.0.0.1:3000, BUZZ_DOMAIN=127.0.0.1; random secrets via openssl rand -hex
docker compose --env-file .env -f compose.yml up -d --wait
```
Relay on ws://127.0.0.1:3000; relay+Postgres+Redis+MinIO all healthy. The Rust
from-source path needs Rust 1.88+/node24+/pnpm10+/just/Hermit AND still needs
the same Postgres/Redis/S3 backend — so Docker is lighter unless you edit Rust.
Agent surface: `cargo install --path crates/buzz-cli` (needs Rust) + npm adapters
`@agentclientprotocol/codex-acp`, `@agentclientprotocol/claude-agent-acp` (
no Rust needed).

**Native desktop (Tauri) launch on Windows** — full step-by-step at
`references/buzz-desktop-windows-launch.md`. Key Windows-specific issues:
- `exec` in Tauri's beforeDevCommand fails on Windows cmd — start Vite
  separately, then launch Tauri with `--config` overriding beforeDevCommand
  to empty.
- cmake needed for `audiopus_sys` Rust crate: `pip install cmake`.
- First launch triggers Windows Defender Firewall popup for `buzz-relay.exe`
  — must click "Allow access" for WebSocket connections to work.
- First Tauri dev launch downloads ~56MB TTS/STT models from HuggingFace.

## Windows / MSYS pitfalls
- npm CLIs install as `.cmd` shims in `%APPDATA%\npm`, NOT on the git-bash PATH.
  Call them by path: `"$APPDATA/npm/<tool>.cmd"`. For MSYS bash, export PATH
  with cygpath conversion to avoid backslash mangling:
  `export PATH="$(cygpath -u "$APPDATA")/npm:$PATH"`.
  Same for `~/.cargo/bin` bins (already MSYS-friendly).
- `curl piped to bash` (rustup/bun installers) fails on this box with a generic
  write error. FIX: download to a file first (`curl -fsSL -o x.exe <url>`), then
  run/unzip. Works reliably where the pipe path silently corrupts (~4113 bytes).
- MSYS `$HOME` = `/c/Users/<user>` == Windows `C:\Users\<user>`; the same file.
  A missing file error like `/c/Users/x/.honcho/config.json` is usually a shell
  vs Windows path resolution issue, not a missing file.

## Honcho Dreaming (autonomous consolidation)
Dreaming = Honcho's periodic "sleep" cycle: two specialists refine the peer
representation over existing conclusions — Deduction (knowledge updates,
contradictions, peer-card facts) + Induction (patterns/preferences/traits,
needs >=2 supporting conclusions). Auto-triggers at 50 new conclusions + 8h
cooldown + idle window, enabled by default (`dream.enabled=True`). You can also
schedule manually or via cron so consolidation runs on a fixed cadence even
below the 50-conclusion threshold.

Using the SDK (honcho-ai installed in the Hermes venv):
```python
from honcho import Honcho
h = Honcho(workspace_id="hermes", api_key=KEY,
           environment="production", base_url="https://api.honcho.dev")
h.get_configuration()                # -> .dream.enabled, .reasoning.enabled
qs = h.queue_status(observer="germ") # total / pending / in_progress / completed
h.schedule_dream(observer="germ", observed="germ")  # omni dream, dedup-safe
```
- Methods live on the `Honcho` object directly: `schedule_dream`, `queue_status`,
  `get_configuration` (NOT nested under `.workspaces` despite docs showing that).
- Dream scope is the (workspace, observer, observed) peer-representation tuple.
  observer==observed = self-observation consolidation.
- Scheduling is a no-op if a dream is already pending/in-progress for that tuple —
  safe to cron without a dedup guard.
- Reasoning must be enabled for dreams to do anything (no conclusions to consolidate).
- Recurring setup: a `honcho-dream-consolidation` cron every ~12h calling
  schedule_dream keeps memory consigation regular regardless of message volume.

## Buzz relay community bootstrap
Fresh `block/buzz` relays return 404 "no community is configured for this host"
even when healthy — the `communities` Postgres table isn't pre-seeded. Fix: insert
a community row keyed on the relay host with the relay signing-key pubkey. See
[references/buzz-community-bootstrap.md](references/buzz-community-bootstrap.md)
for the derivation + upsert recipe (issue #2312).

## Buzz relay community bootstrap
Fresh `block/buzz` relays return 404 "no community is configured for this host"
even when healthy — the `communities` Postgres table isn't pre-seeded. Fix: insert
a community row keyed on the relay host with the relay signing-key pubkey. See
[references/buzz-community-bootstrap.md](references/buzz-community-bootstrap.md)
for the derivation + upsert recipe (issue #2312).

## Buzz multi-agent collaboration setup
To make Hermes + Codex + Claude all talk in shared Buzz channels (2026-08-06):
1. **Auth against the LOCAL relay** (port 3000) with the user's nsec key:
   `export BUZZ_PRIVATE_KEY="nsec1..." BUZZ_RELAY_URL="http://localhost:3000"`.
   The global community relay (`wss://<community>.communities.buzz.xyz`) returns
   403 `relay_membership_required` for CLI calls — local relay has no membership gate.
2. **Create pair/war-room channels** — `buzz channels create` REQUIRES both
   `--type stream|forum` AND `--visibility open|private`:
   ```bash
   buzz channels create --name hermes-codex-collab --type stream --visibility open
   buzz channels create --name hermes-claude-collab --type stream --visibility open
   buzz channels create --name agent-war-room --type stream --visibility open
   ```
3. **Register agents in the Desktop config** at
   `%APPDATA%/xyz.block.buzz.app.dev/agents/managed-agents.json` — a JSON array;
   each entry has `runtime` (`hermes`|`claude`|`codex`), `acp_command`
   (`buzz-acp`|`claude-agent-acp`|`codex-acp`), `model`, `slug` (uuid),
   `is_active: true`, `backend: {"type":"local"}`. Dedupe by name (the file
   accumulates builtins: Bumble/Fizz/Honey + your agents). ACP bridges install via
   `npm install -g @agentclientprotocol/codex-acp @agentclientprotocol/claude-agent-acp`
   (shims land in `%APPDATA%\npm`, need the cygpath PATH fix below).
4. **Agent drafts need BUZZ_AUTH_TAG** — `buzz agents draft-create` returns
   `auth error: agent draft requests require BUZZ_AUTH_TAG` without it; the tag
   is the owner's Desktop auth tag. CLI cannot create agents alone — the draft
   opens a prefilled form in the owner's Desktop for review ("ready for review",
   never "created").
5. **Verify**: `buzz --format compact channels list` (compact flag goes BEFORE
   the subcommand), then `buzz messages send --channel <uuid> --content "..."`
   to smoke-test each channel.
Full CLI reference + pitfalls: `references/buzz-agent-communication.md`.

## Verify cloud/local is live (not guessed)
Probe the target API with the real key:
- Cloud auth: `POST https://api.honcho.dev/v3/workspaces/<ws>/sessions`
  with `Authorization: Bearer <key>` → 201 = valid & writes work; 401 = bad key;
  405 = route exists (auth passed) but wrong method; 422 = auth OK, bad body.
- Local: same host shape against http://localhost:8000.

See references/honcho-cloud-migration.md for the 2026-08-05 migration detail.
