# Desktop/CLI Profile Sync — Discovery Session (2026-06-07)

## The Question

User asked: "how come the hermes desktop app and the cli are not in synce?"

## Investigation

### Setup
- Host: Windows 10, git-bash (MSYS)
- HERMES_HOME: `C:\Users\germi\AppData\Local\hermes`
- HERMES_PROFILE: unset (default profile used by CLI)
- Desktop app: Hermes v0.15.1 (Electron TUI), profile store defaults to `'default'`

### What We Found

Two profiles existed:

1. **Default profile** at `C:\Users\germi\AppData\Local\hermes\`:
   - `state.db`: 750 MB — all session history (TUI + CLI + cron)
   - Model: `deepseek/deepseek-v4-flash`
   - Memory limit: 5,012 chars
   - Cron jobs: 23 active
   - Skills: full set including trading, honcho, self-improving-agent

2. **hermes-trading profile** at `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\`:
   - `state.db`: 200 KB — barely any data
   - Model: `xiaomi/mimo-v2.5`
   - Memory limit: 2,200 chars
   - Cron jobs: 0
   - Skills: hub-synced set
   - Has its own `.env`, `auth.json`, `sessions/`, `memories/`

### Root Cause

The desktop app has a **profile rail** that lets users switch between profiles. If the user clicked the `hermes-trading` profile square in the rail, the desktop would load that profile's state — completely separate from the default profile the CLI uses.

### Key Architecture Insight

Each Hermes profile is a **fully independent instance** sharing only the filesystem parent directory. No cross-profile sync exists by design — profiles are intentional silos for running different tasks with different configs.

### Resolution Paths

1. **Switch desktop to default** (⌘1 or click home icon in profile rail) to match the CLI
2. **Or run CLI under trading profile** with `hermes -p hermes-trading`
3. **No automatic sync** — must manually copy memory/skills/config between profiles

### Files Examined

- `C:\Users\germi\AppData\Local\hermes\config.yaml` — main config
- `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\config.yaml` — trading profile config
- `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\profile.yaml` — profile definition
- `C:\Users\germi\AppData\Local\hermes\honcho.json` — Honcho config with 6 host profiles
- `C:\Users\germi\AppData\Local\hermes\bootstrap-desktop.bat` — desktop bootstrap (uses default profile, no profile override)
- `C:\Users\germi\AppData\Local\hermes\hermes-agent\apps\desktop\src\store\profile.ts` — desktop profile store (defaults to `'default'`)
- `C:\Users\germi\AppData\Local\hermes\hermes-agent\apps\desktop\src\app\chat\sidebar\profile-switcher.tsx` — desktop profile rail UI
- `C:\Users\germi\AppData\Local\hermes\sessions\sessions.json` — gateway session index
