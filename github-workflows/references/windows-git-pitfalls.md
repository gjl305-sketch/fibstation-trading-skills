# Git on Windows (MSYS/bash) — Pitfalls & Workarounds

## Path Format

MSYS bash interprets backslashes as escape characters. Always use forward slashes:

```bash
# WRONG — backslashes eaten or misinterpreted
cd C:\Users\germi\project      # becomes "C:Usersgermiproject"
git add C:\Users\germi\file.ts  # fails silently

# RIGHT — forward slashes work everywhere
cd /c/Users/germi/project
git add /c/Users/germi/file.ts
```

Both forms work on Windows, but forward slashes are safe in ALL contexts (bash, git, Node.js).

## Git Init + node_modules Gotcha

**Problem:** `git add -A` before `.gitignore` exists absorbs thousands of `node_modules` files. Fixing this requires nuking `.git` and re-init.

**Prevention:** ALWAYS create `.gitignore` FIRST, before `git init`. See section above.

## Stuck `.git/index.lock`

**Symptom:** `rm -rf .git` fails with "Device or resource busy" or "Directory not empty"

**Cause:** Another process (IDE, file explorer preview, antivirus, another git process) holds a handle.

**Fix (try in order):**
1. Close any IDE/file explorer windows pointing at the repo → `rm .git/index-lock`
2. If no commits exist: `rm -rf .git` (after closing all handles) → `git init`
3. If commits exist and you can't wait: the lock will release when the owning process exits
4. Do NOT try `shutil.rmtree` from Python within a running agent session — Windows won't release handles mid-process

## GitHub Auth on Windows

- `gh auth login` opens a browser — works on desktop Windows
- `GH_TOKEN` env var: masked by Hermes when reading; use `gh` credential store or embed PAT in remote URL
- Token in remote URL format: `https://<PAT>@github.com/<owner>/<repo>.git`
- `git config --global credential.helper store` saves to `~/.git-credentials`

## MSYS Quirks

| Issue | Fix |
|-------|-----|
| `git status` shows all files as modified (line endings) | `git config --global core.autocrlf true` |
| `chmod` on files inside `.git` fails | Normal on Windows — ignore |
| Slow `git status` on large repos | `git config --global core.fsmonitor true` (if available) |
| `git add -A` times out on node_modules | Use selective `git add` per directory, never `-A` |
