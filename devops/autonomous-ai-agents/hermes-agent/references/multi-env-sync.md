---
name: hermes-multi-env-sync
description: "Use when syncing Hermes Agent state (memory, skills, config, cron) between two Hermes instances — e.g. WSL Ubuntu and Windows, or two separate WSL distros. Covers the read-from-one/write-to-other pattern, what to sync, merge strategy for memory, and pitfalls like duplicate cron jobs or profile mismatches."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [hermes, sync, multi-env, wsl, memory, skills, config]
    related_skills: [hermes-agent, wsl-dev-workflows]
---

# Hermes Multi-Environment State Sync

## Overview

When two Hermes Agent instances exist on the same machine (e.g., WSL Ubuntu at `/home/germ/.hermes/` and Windows at `C:\Users\germi\AppData\Local\hermes\`), their state diverges over time. This skill covers the read-merge-write pattern for syncing memory, skills, config, cron jobs, and profile settings from one instance to another.

## When to Use

- User asks to "load everything from WSL" or "sync the two agents"
- After significant config/skill changes on one side, the other side needs updating
- Setting up a fresh Hermes instance and wanting to import known-good state from another
- Debugging why two instances behave differently for the same task

## What Lives Where (WSL ↔ Windows)

| Artifact | WSL Path | Windows Path |
|----------|----------|-------------|
| Config | `~/.hermes/config.yaml` | `%LOCALAPPDATA%\hermes\config.yaml` |
| Memories | `~/.hermes/memories/` | `%LOCALAPPDATA%\hermes\memories\` |
| Skills | `~/.hermes/skills/` | `%LOCALAPPDATA%\hermes\skills\` |
| Honcho config | `~/.hermes/honcho.json` | `%LOCALAPPDATA%\hermes\honcho.json` |
| Cron jobs | `~/.hermes/cron/jobs.json` | `%LOCALAPPDATA%\hermes\cron\jobs.json` |
| Profiles | `~/.hermes/profiles/<name>/config.yaml` | `%LOCALAPPDATA%\hermes\profiles\<name>\config.yaml` |
| SOUL.md | `~/.hermes/SOUL.md` | `%LOCALAPPDATA%\hermes\SOUL.md` |

## Workflow

### Step 1: WSL → Windows Read

From the Windows side, use `wsl.exe -d Ubuntu -- bash -c "..."` to read files:

```bash
wsl.exe -d Ubuntu -- bash -c "cat ~/.hermes/memories/*"
wsl.exe -d Ubuntu -- bash -c "cat ~/.hermes/honcho.json"
wsl.exe -d Ubuntu -- bash -c "cat ~/.hermes/cron/jobs.json"
wsl.exe -d Ubuntu -- bash -c "find ~/.hermes/skills -maxdepth 1 -type d | sort"
wsl.exe -d Ubuntu -- bash -c "find ~/.hermes/skills -name 'SKILL.md' -path '<skill>/*'"
```

### Step 2: Merge Strategy Per Artifact

**Memory** (`memories/`): Read all WSL memory files. For each entry, use the `memory` tool on Windows:
- `action='add'` for entries that don't exist on Windows yet
- `action='replace'` + `old_text=<unique substring>` for entries that exist but are stale
- **Dedup check**: Windows memory has a char budget. Consolidate verbose entries before adding new ones. Replace before adding when near the limit.

**Skills** (`skills/`): Two paths:
- *If the skill exists on both sides*: Compare. Patch the Windows side if WSL has newer content (`skill_manage(action='patch')`).
- *If the skill only exists on WSL*: Create it on Windows via `skill_manage(action='create')` with `category=<matching-category>` and full SKILL.md content.
- Don't just link to the WSL path — Windows Hermes can't read WSL filesystem at runtime.

**Config** (`config.yaml`, `honcho.json`): Read and compare. Note differences. Critical config keys to check:
- `model.default` and `model.provider`
- `memory.provider` (honcho vs local)
- `timezone` (must be IANA format — `'central'` is invalid, use `'America/Chicago'`)

**Cron jobs** (`cron/jobs.json`): Read the WSL job list. Compare with Windows `cronjob(action='list')`. Cron jobs are instance-specific — do NOT duplicate jobs that already exist on both sides.

**Profiles** (`profiles/<name>/config.yaml`): Read and compare per-profile config.

### Step 3: Load Skill Content

For key skills that were synced, read their full SKILL.md content via `wsl.exe -d Ubuntu -- bash -c "cat ~/.hermes/skills/<category>/<name>/SKILL.md"` and either:
- Use `skill_manage(action='create')` to create on Windows
- Or use `skill_manage(action='edit')` to fully replace if the skill already exists

### Step 4: Verify

After syncing:
1. Run `skills_list` to confirm skills landed
2. Read back memory entries to confirm loaded
3. For skills: `skill_view(name=<skill-name>)` to confirm content
4. For cron: `cronjob(action='list')` to confirm jobs

## Pitfalls

0. **Cron job timeouts chain into delivery failures.** If a script times out after 120s, its result won't be delivered either. Before syncing cron state, check `last_status` and `last_delivery_error` on both sides. See `references/cron-troubleshooting.md` for the full pattern.

1. **Don't create duplicate cron jobs.** Creating the same job on both WSL and Windows means it fires twice. Decide which instance owns which jobs.

2. **Memory char budget.** Consolidate verbose WSL entries before importing to Windows. Replace before adding when near the limit.

3. **Skills aren't auto-shared.** Creating a skill on both sides creates two independent copies. Document which side is canonical for custom skills.

4. **WSL bash commands can timeout.** Complex `find` or `cat` commands over `wsl.exe` may timeout at 10s. Break into separate calls.

5. **WSL distro can die and take everything with it.** If `wsl.exe -d <Distro>` returns `E_UNEXPECTED`, the distro is corrupted. The filesystem is inaccessible via UNC path, `wsl --export` fails, and no commands can run inside it. Recovery: `wsl --shutdown` may clear the dead instance (confirm via `wsl -l -v`). There is no data recovery path once the distro is dead — only backups survive. See `references/wsl-corruption-recovery.md`.

6. **WSL deletion is silent after shutdown.** Running `wsl --shutdown` when a distro is already corrupted can trigger its automatic removal. Subsequent `wsl --unregister <Distro>` says "There is no distribution with the supplied name." Always verify via `wsl -l -v` before proceeding.

7. **Config.yaml is protected from file writes.** The `patch` and `write_file` tools refuse to modify `config.yaml`. Config changes must be made via `hermes config set <key> <value>`, `hermes config edit`, or manual editing. Never rely on `patch` for config migration.

8. **`hermes config set` fails with PermissionError when gateway is running (Windows).** The gateway process holds a file lock on `config.yaml`. The CLI's `atomic_yaml_write` tries `os.replace()` which hits `[WinError 5] Access is denied`. Workaround: edit the YAML directly with Python:
   ```python
   python3 -c "
   import re
   with open(r'C:\\Users\\germi\\AppData\\Local\\hermes\\config.yaml', 'r') as f:
       content = f.read()
   content = content.replace('old_value', 'new_value', 1)
   with open(r'C:\\Users\\germi\\AppData\\Local\\hermes\\config.yaml', 'w') as f:
       f.write(content)
   "
   ```
   Then `/restart` the gateway to pick up the change. This only affects Windows when the gateway service is active — on WSL/Linux, `hermes config set` works fine even with the gateway running.

8. **Memory char budget during migration.** The memory tool enforces a char limit per target (default 2,200 for `memory`, 1,375 for `user`). Consolidate verbose entries and use `action='replace'` instead of `action='add'` when near the limit.

9. **Path translation.** When reading config files with absolute paths, update them for the target environment (WSL `/home/germ/` → Windows `C:\Users\germi\`).

10. **Model/provider mismatch.** Confirm with user before overwriting model settings from one instance to another.

11. **Honcho is per-instance.** If both instances point at different Honcho servers, memory is completely separate. Check `honcho.json` `baseUrl` before assuming shared memory.

12. **`wsl-dev-workflows` skill may not exist on Windows.** This WSL-only skill was deleted with the Ubuntu distro. Do not reference it in Windows workflows.

13. **Docker external volumes with WSL bind-mounts die with the distro.** If a Docker volume was created via WSL (e.g., `docker volume create` inside WSL) with a bind-mount path like `/run/desktop/mnt/host/wsl/...`, deleting the WSL distro orphans the volume. The volume shows in `docker volume ls` but its source path no longer exists. Containers using it fail to start with `failed to mount local volume: no such file or directory`. Recovery: `docker stop <containers> && docker rm <containers> && docker volume rm <orphaned_volume> && docker volume create <volume_name>`. Then `docker-compose up -d`. Data in the old volume is lost — recreate from backups. See `references/docker-volume-recovery.md`.

14. **Docker Compose files with redacted/placeholder API keys crash-loop containers.** After WSL migration, compose files copied from WSL may contain redacted values (`AUTH_USE_AUTH=***`), truncated keys (`LLM_OPENAI_COMPATIBLE_API_KEY=LLM_OP...`), or entire missing services (file line numbers jump, e.g., line 25 → 46). Before attempting to start containers: validate the compose file with `docker-compose -f <file> config`, read the full file to check for gaps, and inspect original container env vars (`docker inspect <container_id> --format '{{json .Config.Env}}'`) for the real values. If keys cannot be recovered, report the blocker to the user — do not guess or fabricate placeholder values.

## One-Shot Recipe: Full WSL Import

```
1. Read all WSL memories → memory tool (add/replace)
2. Read WSL honcho.json → compare with Windows honcho.json
3. Read WSL cron jobs → note differences, don't duplicate
4. List WSL skill categories → diff against Windows skills_list
5. Read key skill SKILL.md files → skill_manage create/patch on Windows
6. Read profile configs → compare and note drift
7. Verify: skills_list, memory, cronjob(action='list')
```
