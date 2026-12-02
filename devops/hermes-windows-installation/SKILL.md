---
name: hermes-windows-installation
description: Hermes Windows install skill
---
# Hermes Windows Installation Skill

## Overview
This skill covers Hermes Agent installation and setup on Windows platforms, including MSYS2, WSL, and native Windows environments.

## Platform Detection
The bash install script (`scripts/install.sh`) explicitly rejects MSYS platforms with:\n`unsupported platform: MSYS_NT-10.0-19045. On Windows use install.ps1.`\n\nThis is a hard platform check in `check_platform()` that maps `uname -s` values. MSYS is not in the supported list (Linux*, Darwin*).\n\n## Alternative Installation Methods
### PowerShell Setup
The recommended Windows entry point is `setup-hermes.ps1`, which manages:
- pm/lock.json verification
- uv bootstrap from pinned artifacts
- Stage-by-stage environment setup\n\n### Manual Verification
Since Hermes may already be installed (as in this session), always verify:\n1. Check `hermes --version` for existing installation
2. Confirm Python/uv availability
3. Validate the install directory structure\n\n## User Preferences (Embedded)
- **Action-first**: Execute immediately, no confirmation round-trips
- **No question-asking**: User explicitly stated "don't ask me any more questions"
- **Concise verified output**: Real tool output, not descriptions
- **No permission-seeking**: Direct execution within authorized permissions
- **Hates poetic/fake UI**: Clean Linear-style dark preferences
- **Telegram 8219703246**: Used for async + instant bot alerts\n\n## Pitfalls & Workarounds
### Pitfall: MSYS Platform Rejection
- The bash install script checks `uname -s` and blocks MSYS
- Workaround: Use PowerShell setup or verify existing installation
- Never silently reinterpret the goal when platform matters\n\n### Pitfall: Non-interactive Mode Expectations
- `--non-interactive` skips setup and gateway stages
- User prefers automatic execution without input prompts\n\n## Always-On Rules
- Run `hermes --version` to verify existing installation before attempting fresh install
- If Hermes is already functional (as verified: v0.23.2, Python 3.14.9, uv 0.11.3), treat install as complete
- Prefer PowerShell `setup-hermes.ps1` over bash `install.sh` on Windows platforms\n\n## Commands That Work
```bash
# Verify existing installation
hermes --version

# Check uv and Python
uv --version
python3 --version

# If fresh install needed on Windows:
powershell -ExecutionPolicy Bypass -File .\setup-hermes.ps1
```\n\n## References
- `references/hermes-platforms.md` - Detailed platform compatibility notes
- `references/hermes-install-troubleshooting.md` - Common install issues and fixes