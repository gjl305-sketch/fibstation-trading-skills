---
name: windows-disk-audit
category: devops
description: "Use when a Windows drive is near-full and needs auditing."
version: "1.0.0"
author: hermes-curator
license: MIT
metadata:
  hermes:
    tags: [windows, disk, storage, audit]
    related_skills: [docker-management, hermes-startup-cleanup]
---

# Windows Disk Storage Audit (read-only)

## When to Use

Use whenever a Windows drive is unexpectedly full and the user wants to know
WHERE the space went — before any deletion, prune, or compaction is even
discussed. Also the right home for follow-up cleanup after a wedge filled a
drive with dumps/logs/temp files.

Always audit before any deletion. Never delete/modify during the audit pass.

## Procedure

1. **Quick facts first** (seconds, before any walk):
   - Used/free: `powershell.exe -NoProfile -Command 'Get-PSDrive C | Select Used,Free | Format-List'`
   - Root system files: `powershell.exe -NoProfile -Command 'Get-ChildItem C:\ -Force -File | Sort Length -Descending | Select -First 6 Name,@{n="GB";e={[math]::Round($_.Length/1GB,1)}}'` — catches pagefile.sys/hiberfil.sys/swapfile.sys
   - Containers: `docker system df` (reclaimable split) and `wsl --list -v` (quote it — MSYS mangles the UTF-16 output)
   - Recycle bin: `Get-ChildItem C:\`$Recycle.Bin -Recurse -Force -File | Measure Length -Sum`
2. **Full tree walk** via `scripts/c_drive_audit.py` (this skill) — one os.walk pass, ~20 min on 3M files. It aggregates bytes by top-level directory, lists every file >=500MB, takes a depth-2 split of Docker/Windows/Users/ProgramData/Program Files, and compares vhdx logical vs allocated size. Run it in the background and poll — it exceeds foreground timeouts.
3. **Distinguish logical from allocated.** Report BOTH for virtual disks: GetCompressedFileSizeW (the script does it) vs `st_size`. A dynamically-expanded VHDX can hold far less live data than its file size (freed-but-untrimmed blocks); its real contents come from `docker system df`.
4. **Reconcile.** Sum the walk's logical totals and explain the delta vs the drive's used bytes via: sparse/trimmed vhdx, allocated-vs-logical pagefile, NTFS compression. Unexplained delta = check System Volume Information (shadow copies).
5. **Admin-only areas, report as unknown** (never fake numbers): `fsutil volume diskfree C:`, `vssadmin list shadowstorage`, System Volume Information all require elevation. Say so and hand the user the one-liner to run elevated.

## Known repeated consumers (check these first)

- `%LOCALAPPDATA%\Docker\wsl\disk\docker_data.vhdx` — grows monotonically; `docker system prune` frees inside, vhdx file itself only shrinks via Docker Desktop quit + diskpart/Optimize-VHD compaction
- `~/.local/share/opencode/opencode.db` — opencode CLI session DB, grows unbounded
- `~/.git` in the HOME ROOT, `~/.codex/.tmp/marketplaces/.staging/marketplace-upgrade-*`, and orca `codex-runtime-home/home/.tmp/marketplaces/.staging/*` — aborted git/marketplace-upgrade staging dirs full of ~500MB duplicated packs
- `%TEMP%\swap.vhdx` leftovers from WSL/Docker sessions
- Hermes `.curator_backups/skills.tar.gz`, `state.db.pre-update-emergency-*.bak`, duplicated skill `.git` packs across profile copies
- `C:\tmp`, `C:\pyt*` scratch/pytest leftovers

Always confirm with a `git log` / directory listing before classifying a repo-looking dir as junk.

## Cleanup execution (after user approves a stage)

- The user approves ONE stage at a time, in writing, with hard boundaries listed. Execute exactly those targets — nothing adjacent that "looks like the same junk" — then STOP and report before the next stage.
- Before deleting: record used/free (`Get-PSDrive C`), verify each target still exists and matches the audit's path+size. After: record again and report per-target reclaimed, total, current utilization, anything skipped and why, and any delta vs the estimate.
- Test-delete ONE directory first (`rm -rf <one dir>; ls <dir>`) to surface permission/lock problems before committing to the batch.
- Delete stale `%TEMP%\swap.vhdx` only after proving they're detached: file attributes must be just `Archive,Compressed` (live WSL/Docker swap disks are locked or lack Compressed) and no running instance should own them. Expect ONE to be busy — the active docker-desktop VM keeps a live swap.vhdx in %TEMP%; skip it (`Device or resource busy`), don't force.
- Get-PSDrive counts differ from du/ls sums by a couple GB (allocation rounding, NTFS compression) — a stage landing within ~10% of estimate is on-target; explain the gap, don't chase it.

## Report shape the user expects

Descending table of dirs/files with sizes, logical-vs-allocated called out for vhdx/pagefile, reconciliation against used bytes, then THREE buckets: clearly disposable / potentially disposable but requires review / must preserve — and a cleanup sequence with estimated GB per stage. Wait for approval before executing anything.

## HOME .git verdict procedure (Part of a cleanup stage)

A `~/.git` in the HOME ROOT is usually an agent accident, but prove it before `rm -rf`:
reflog identities are agent-owned (`hermes@localhost`-style), commits are empty "Initial
commit"s (0 files in tree, `git show HEAD` fails on a corrupt tree), no remotes/worktrees/
`core.worktree`, stale `index.lock`, and the bulk is unreferenced loose blobs + aborted
`tmp_pack_*` packs (verify-pack says bad). Then confirm every real repo resolves its OWN
git dir (`git rev-parse --git-dir` from inside it) before removing, and re-verify one real
repo's log/status after. Size subdirectories directly (`objects/pack`, `objects/xx/`) — a
full `du` of a multi-GB `.git` times out.

## Docker reclaimability audit (read-only)

`docker system df` for the totals, `docker system df -v` for per-image, `docker builder du`
for cache (its Reclaimable line is authoritative and often exceeds system df's estimate),
`docker ps -a --filter status=exited` for stopped containers, `docker images -f dangling=true`
for `<none>` images, `docker volume ls -f dangling=true` for orphan volumes. NEVER report
"dangling volumes" as safe to delete — named volumes (buzz-*, hindsight-data, prometheus)
appear dangling while holding platform data; only anonymous-hash volumes are auto-safe.
Map every stopped container/dangling image to an owner (FibStation/Hermes/comedy-video
stack) before classifying. Remind in the report that prune frees space INSIDE docker_data.vhdx
only — the vhdx file stays big until a separate compaction stage.

## Pitfalls

- Quote `$_` PowerShell one-liners with SINGLE quotes in bash — bash eats `$_.Length` otherwise.
- `du -sh` on big Windows trees times out (20+ min); the single-pass python walk is the only sane full-tree method. Never sort humanized strings — sort raw bytes, format at print time.
- Never touch durable ledgers, repos, secrets, or Docker volumes during the audit; classify them as must-preserve.
- Deleting a path the audit found can fail with `Device or resource busy` even when its siblings delete cleanly — that's a live process still holding it (e.g. the running docker-desktop VM's swap). Skip the locked file, name it in the report as owned-by-live-process, never force.
