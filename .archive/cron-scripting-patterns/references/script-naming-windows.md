# Script Naming Conventions & Path Resolution

**Timing issue:** 2026-06-05 session - cron jobs failing with "Script not found" errors.

## Problem

Cron jobs referenced scripts with hyphens (`small-cap-gappers.py`) but actual files use underscores (`small_cap_gappers.py`).

## Discovery Pattern

Use this terminal command to find the actual script names:

```bash
# Find scripts directory
ls ~/AppData/Local/hermes/scripts/

# Search for specific functionality
grep -l "gapper\|mover" ~/AppData/Local/hermes/scripts/*.py
```

## Resolution

When a cron job reports "Script not found":
1. List the scripts directory: `ls ~/AppData/Local/hermes/scripts/`
2. Compare names in cron job vs actual filenames
3. Either rename the script file OR update the cron job to use the correct name

## Typical Filename Patterns

| Function | Actual Filename | Hyphenated Name (often wrong) |
|----------|-----------------|-------------------------------|
| Small-cap gappers | `small_cap_gappers.py` | `small-cap-gappers.py` ❌ |
| Crypto movers | `crypto_movers.py` | `crypto-movers.py` ❌ |
| Fast crypto scanner | `fast-crypto-scanner.py` | N/A (already correct) |
| Fast peak scanner | `fast-peak-scanner.py` | N/A (already correct) |

## Lesson

Always verify script filenames match what the cron job expects. Python convention favors underscores; cron jobs may have been configured with hyphens based on job name conventions.

---

## Windows Path Formats in Bash/MSYS Terminal

**Issue discovered:** 2026-06-08 session - cron job command using Windows backslash paths failed in bash/MSYS terminal.

### Problem

Commands in cron job prompts (and direct terminal use) that use Windows-style paths with backslashes:

```bash
python C:\Users\germi\AppData\Local\hermes\scripts\fast-crypto-scanner.py --min-change 1 --limit 20
```

**Fail** in bash/MSYS because backslashes are interpreted as escape characters.

### Solution

Use forward-slash paths or MSYS-style paths:

```bash
# Forward-slash format (works in MSYS)
python C:/Users/germi/AppData/Local/hermes/scripts/fast-crypto-scanner.py --min-change 1 --limit 20

# MSYS-style path (also works)
python /c/Users/germi/AppData/Local/hermes/scripts/fast-crypto-scanner.py --min-change 1 --limit 20
```

### Root Cause

The Hermes terminal tool runs commands through bash (git-bash/MSYS), NOT PowerShell or cmd.exe. This means:
- Path separators must be forward slashes (`/`) not backslashes (`\`)
- Drive letters can be referenced as `/c/...` or `C:/...`
- `~` expands to the MSYS home (`/c/Users/<user>`), not the Windows user profile

### Quick Reference

| Context | Path Format | Example |
|---------|-------------|---------|
| Chron `workdir` in cron job config | Forward slashes | `C:/Users/germi/AppData/Local/hermes/scripts` |
| Terminal commands (bash/MSYS) | Forward slashes or MSYS | `C:/Users/...` or `/c/Users/...` |
| Python `Path()` / `os.path` | OS-native (backslashes OK) | `Path("C:\\Users\\...")` |
| YAML/JSON config strings | Forward slashes | `C:/Users/...` |

### Detection Pattern

When a script "doesn't exist" but you KNOW it's there:
1. Try the command with forward slashes
2. Try the MSYS-style `/c/...` path
3. Use `which python` and `ls /c/Users/...` to verify the environment

See also: `references/scheduler-shlex-patch.md` for the argument-passing fix that also affects path handling.