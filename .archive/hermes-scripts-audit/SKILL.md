---
name: hermes-scripts-audit
description: >-
  Audit, categorize, and clean the Hermes scripts directory (~/AppData/Local/hermes/scripts/).
  Detects duplicates by md5 hash, cross-references against cron jobs for alive/dead
  classification, identifies dead infrastructure references (removed services like Ruflo,
  dashboard v3), and consolidates experiments into production versions. Use when the
  scripts directory has grown unwieldy, when cleaning up after infrastructure removal,
  or when user asks to review/organize scripts.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [scripts, cleanup, audit, maintenance, devops]
    category: devops
when_to_use:
  - Scripts directory has 50+ files and needs organization
  - After removing infrastructure (Ruflo, dashboard v3, etc.) to clean refs
  - User asks to review, audit, or clean up scripts
  - Detecting duplicate or near-duplicate scripts
  - Cross-referencing scripts against active cron jobs
  - Skills directory has broken symlinks blocking skill_view/skill_manage
when_not_to_use:
  - Single script edit or creation
  - Scripts directory is already clean (<20 files)
---

# Hermes Scripts Directory Audit

## Context
Trading scripts live in **multiple** paths that must not be confused:

| Path | Role (2026-08-05+) |
|------|--------------------|
| `Desktop/trading-system-overhaul-2026-07-23/scripts` | **Live** cron + Fib Station scripts |
| `AppData/Local/hermes/scripts` | Cron default resolve dir — may be **empty** after migration |
| `Desktop/.../scripts/scripts/` | Nested duplicate — archive candidate (archived 2026-08-05) |

Without periodic audits the tree grows duplicates, dead infra refs, and nested mirrors.

**When crons say Script not found:** retarget job `workdir` to the live Desktop path — do not rebuild hermes/scripts unless the user asks. See `cron-scripting-patterns` → workdir retarget / `references/cron-workdir-retarget-2026-08-05.md`.

## CRITICAL RULE: NEVER KILL THE GATEWAY

When performing any process cleanup during an audit:
- Kill child MCP processes ONLY (alpaca-mcp, moomoo-mcp, tradier-mcp, etc.)
- NEVER kill the gateway process (pythonw.exe / hermes.exe serving the gateway)
- If the gateway respawns MCPs after you kill them — STOP. That is correct behavior.
- User explicitly corrected: "stop closing the gateway... you shutdown every time"
- Accept some MCP duplication over losing the core service

## Audit Workflow (6 Steps)

### 1. Inventory
```bash
ls -laS scripts/ | head -80    # biggest first
ls scripts/ | wc -l             # total count
ls scripts/ | grep -oE '\.[^.]+$' | sort | uniq -c | sort -rn  # by extension
du -sh scripts/                 # total size
```

### 2. Cross-reference with cron jobs
```bash
# Get all cron jobs and their scripts
hermes cron list --json
# Mark anything called by cron as ALIVE — these are protected
```
Cron-alive scripts are NEVER deleted or moved without updating the cron job first.

### 3. Duplicate detection
```bash
# Exact duplicates (same content)
md5sum *.py | sort | uniq -w32 -d
# Near-duplicates (name pattern: underscore vs hyphen)
ls *-* *_* 2>/dev/null | sort
```
Delete exact duplicates. For near-duplicates, keep the newer/underscore version.

### 4. Dead infrastructure scan
```bash
# Ruflo refs (removed 2026-07-19)
grep -rl "ruflo\|claude.flow\|agentdb" *.py
# Dashboard v3 refs (port 8767 dead)
grep -rl "8767\|dashboard.v3\|fibo_dashboard" *.py *.bat
```
Strip dead refs or delete the script if it's primarily about removed infra.

### 4b. Unwired modules scan
```bash
# Check if standalone modules are actually imported by any active script
grep -rl "StopLossEnforcer\|RatchetLedger\|auto_stop_loss\|position_ratchet" *.py
```
If a module exists in `scripts/` or `.hermes/desktop-attachments/` but is NOT imported by any cron-alive script, it's dead code. Desktop attachments (`.hermes/desktop-attachments/`) are files the user shared — they are NOT automatically deployed. See `trading-pitfalls` skill → "Desktop Attachments ≠ Deployed Modules" pitfall.

### 5. Categorize
Group files into functional categories:
- **INFRASTRUCTURE**: startup, cleanup, health, process management
- **TRADING**: scanners, market data, trading logic, backtests
- **VOICE**: voice agents, TTS, STT, audio delivery
- **INTEGRATION**: MCP bridges, Honcho, memory, external services
- **MISC**: utilities, experiments, one-off tools

### 6. Actions per category
| Action | When | Example |
|--------|------|---------|
| DELETE | Exact duplicates, junk files | `hermes-clean-start.py` (= `hermes_clean_start.py`) |
| ARCHIVE | Experiments superseded by production | 18 vision_scan_*.py → archive/ |
| STRIP | Script has dead refs but is otherwise useful | Remove ruflo imports from self_improvement_loop.py |
| MOVE | Trade cron scripts belong in fib station | profile-health-*.py → fib-station/scripts/ |
| KEEP | Cron-alive, active infrastructure | hermes_cleanup.py, health_watchdog.py |

## Pitfalls
- **Gateway respawns killed MCPs** — the gateway maintains its child processes. Killing MCPs while gateway runs is temporary; they come back. Only do full gateway restart for config changes.
- **Embedded line numbers in file content** — some files have `N|content` format. Read raw to understand actual structure.
- **Stale test files** — tests/ directory may reference removed infrastructure. Delete stale tests.
- **md5sum on Windows** — use `md5sum` from MSYS bash, not PowerShell. PowerShell uses `Get-FileHash`.
- **Data files in scripts/** — trade_outcomes.json, scanner_log.json belong in logs/, not scripts/.
- **Broken symlinks in skills/ (RECURRING — 3rd occurrence Jul 2026):** `~/.hermes/skills/` accumulates broken symlinks from external skill installs (`npx skills add`, `npx github:...`). They point at `~/.agents/skills/` which may not exist. Symptom: `skill_view` / `skill_manage` fail silently or error with no obvious cause. Clean:
  ```bash
  find ~/.hermes/skills -maxdepth 2 -type l ! -exec test -e {} \; -print -delete
  ```
  Occurrences: 38 symlinks (Jul 18), 35 symlinks (Jul 20). Run after any external skill install.

- **Duplicate venv directories (`.venv` vs `venv`):** The `hermes-agent/` directory can accumulate both `venv/` and `.venv/` — one is the active Python environment, the other is a stale duplicate from a different `uv sync` run or Python version. Check which is active via `sys.executable` and `hermes --version`. The older one (typically `.venv` with an older hermes_agent version) can be safely removed. Always verify the active venv before deleting.

- **scripts/ vs scripts/scripts/ duplication (2026-08-05):** The `scripts/scripts/` subdirectory is a near-exact mirror of `scripts/` — 11 files are identical (same name, same content), and ~60+ files exist only in `scripts/scripts/`. The `scripts/scripts/` dir appears to be a stale copy from an earlier refactor. When auditing, check both directories and treat `scripts/scripts/` as a candidate for archival. Use `comm -12` on sorted basenames to find exact duplicates, then `diff` to confirm identity.

- **Desktop overhaul `scripts/` is the live path, not hermes/scripts and not scripts/scripts/:** Cron `workdir` must point at `Desktop/trading-system-overhaul-2026-07-23/scripts`. Nested `scripts/scripts/` is not wired (archived 2026-08-05 to `archive_unused_scripts_*` + tar.gz). Empty hermes/scripts is expected post-migration — fix jobs via workdir retarget, don't assume restore-by-copy.

- **Stale hermes/scripts shadow directory causes patch drift (2026-08-06):** The cron runner may resolve scripts from `C:\Users\germi\AppData\Local\hermes\scripts\` even when `workdir` points at the Desktop overhaul dir. If the old dir contains stale script copies, patches to the Desktop tree won't take effect. **Fix:** Back up the old dir and create a symlink: `os.rename(old, old+'.bak-20260806-stale'); os.symlink(new_dir, old, target_is_directory=True)`. See `cron-scripting-patterns` → `references/cron-stale-script-dirs-symlink-fix.md`.

- **scripts/ also has a nested `scripts/` subdirectory** (scripts/scripts/scripts/) — triple-nested. This is artifact of repeated refactors. Archive the entire `scripts/scripts/` tree when cleaning.

- **Import-graph based cleanup (2026-08-30):** Deleting files based solely on "not in cron" is dangerous. The live server loads modules through a dynamic import chain:
  `windows_fib_station_server.py` → `hermes-bridge.py` → `hermes_bridge_ext.py` → `_script_mod()` / `_load_extensions()` → 30+ modules.
  Several load-bearing modules (e.g. `position_ratchet.py`, `trade_history.py`, `performance_snapshot.py`) are NOT in cron jobs but ARE imported at runtime. **Always build the import closure from the three entry points before classifying files as safe to delete.** Use `ast` to extract all `import` / `from` / `importlib` edges, then transitively walk the graph. Only files with zero paths from entry points are safe orphans.

- **Dynamic imports via importlib / _script_mod are live edges:** The `_script_mod(name)` pattern in `hermes_bridge_ext.py` loads `scripts/{name}.py` at runtime. Files loaded this way (e.g. `ruflo_memory.py`, `options_chain.py`, `options_speculative_scanner.py`, `options_backtester.py`) will NOT appear in static grep of the entry points but ARE runtime dependencies.

- **Position_ratchet.py proof (2026-08-30):** Deleting `position_ratchet.py` crashed the server with `FileNotFoundError: 'C:\\Users\\germi\\Desktop\\trading-system-overhaul-2026-07-23\\scripts\\position_ratchet.py'` because `hermes_bridge_ext.py:_load_extensions()` loads it. Restored via `git checkout` and server recovered.

- **"0 refs" from grep can be false negatives:** `backtest_store.py` showed 0 refs in static search but is reachable via `/api/backtest` route in `windows_fib_station_server.py:2813`. Always cross-check route registrations against the import graph.

- **Vendored copies must re-derive repo-root depth (2026-09-06):** When copying a script from `scripts/` into `desks/<desk>/` (or `desks/<desk>/common/`), every `Path(__file__).resolve().parents[N]` / `_REPO_ROOT` / `SCRIPTS_DIR` line shifts: at `desks/<desk>/x.py` the repo root deepens by +1 (parents[1]→[2]), at `desks/<desk>/common/x.py` by +2 (parents[1]→[3]); `SCRIPTS_DIR` in a vendored decision_log intentionally stays at the desk dir (parents[1]) so logs land in `desks/<desk>/logs/`. Skipping this wrote crypto state/decision logs into a nested `desks/desks/<desk>/` tree (live crons ran with wrong root for a weekend window) and even had 2 files tracked in git. After ANY copy-into-desk-refactor, grep the tree for `parents[` and verify each index against the file's depth, then re-run dry-runs.

- **Codex review gate before deletions (2026-08-30):** User requires `review with codex before making changes` when pruning `scripts/`, `bridge/`, `shared/`, `desks/`, `cron/`. Dispatch Codex (or equivalent reviewer) to build the import closure from the three live entry points before classifying orphans. Do not delete until the reviewer returns a `keep/delete` list with `path:` evidence. While Codex owns the worktree (`ARCHITECTURE_VERIFICATION_2026-08-30.md` updating, `desks/*/cloudflare/` rebuilding), poll read-only (`git status --short`, `ARCHITECTURE_VERIFICATION_*.md`) and do not stage, commit, restart, or delete. Resume only after user says `proceed`.

- **Ground the audit in the repo's ownership contract first:** If the repo has an `OWNERSHIP.yaml` (owner roots, `forbidden_imports`, legacy policy), read it before classifying anything as stale or misplaced. For this stack it declares server/desks/bridge owners, per-desk `forbidden_imports` (desks must not import `scripts`, `shared`, or sibling desks), and a legacy policy ("none may remain in the final runtime graph"). A file that looks misplaced may be an allowed legacy entrypoint (e.g. `scripts/windows_fib_station_server.py` under server owner, `hermes_bridge.py` as a deliberate alias re-export); a file that looks fine may violate the contract (desk scalpers importing `scripts.*`). The contract defines what "stale" means — report the violations even when the fix is gated on another agent.

- **Frontend dist routes break when cleanup deletes tracked build output:** `shared/copilot-runtime/a2ui/dist/` was once git-tracked and later gitignored; when its hashed assets were deleted from disk, the server's `_serve_a2ui_static()` (`/a2ui`) served a broken shell (index.html with no assets). Before deleting any dist/build output, check for server routes that serve it. Rebuild recipe: `npm run build` in `shared/copilot-runtime/a2ui` (vite build + a node step copying `shared/assets/fibo-copilot-logo.jpg` → `dist/assets/fibo-logo.jpg`); the logo only existed in a worktree, and when missing the vite build still succeeds but the post-build logo copy exits ENOENT, leaving a dist without `fibo-logo.jpg`. Restore the logo at `shared/assets/fibo-copilot-logo.jpg` (read-copy from the worktree), re-run the copy, then verify `/a2ui/` and `/a2ui/assets/fibo-logo.jpg` over HTTP. — restore BEFORE blaming the runner (2026-08-31):** A prior cleanup deleted 7 of 12 scripts referenced by `scripts/cron/jobs.json` (crypto_scalper.py, ruthless-momentum-scalper*.py, eod-flatten-extended.py, germ_executor.py, etc. plus `trading/shared/telegram_command_handler.py` and `notifier.py`). Symptom in `scripts/cron/runner_<desk>.log`: `MISSING script: <entry>.py` + `ModuleNotFoundError: No module named 'trading.shared.notifier'` + recurring `PARKED after N consecutive failures`. Fix: **all were recoverable with `git checkout HEAD -- <path>`** — they were tracked-but-deleted, not truly gone (and the `_archive_2026-08-30` zips did NOT contain them; the emulation zips did for some). After restore, verify with an **import-chain test** (`sys.path.insert(0, repo_root)` then `__import__` each referenced module) — py_compile alone passes dash-filename scripts but misses import errors.

- **jobs.json names entrypoints only — intra-package deps get missed (2026-08-31):** A presence audit keyed on jobs.json `script:` fields found 12/12 OK, yet `crypto_scalper.py` failed at runtime with `ModuleNotFoundError: No module named 'crypto_strategy'` because `crypto_strategy.py` is an *imported dep*, not a cron entry. Restore ALL modules in the import graph, not just the entrypoints. Same class of bug as the `position_ratchet.py` dynamic-import lesson — always build the import closure.

- **Stale per-desk Task Scheduler entries survive desk purge (2026-08-31):** `FibStationCron-moomoo` remained registered + firing (`runner_moomoo.log` reconnecting) after the moomoo desk was archived/OpenD removed and jobs.json had 0 moomoo entries. `schtasks /delete` requires elevation on these (Access denied) — use `Start-Process schtasks -ArgumentList '/delete','/tn','<task>','/f' -Verb RunAs -Wait`. Verify with `schtasks /query /tn <task>` → "cannot find the file" means gone.

- **Other agents' worktrees stay read-only even under an approved full cleanup:** When the user notes Codex/Command Code/another agent is mid-session (typically working in a git worktree like `.pr2-moomoo-clean` or an Orca workspace), stay report-first and confirm cleanup scope. Even after a "full cleanup now" approval the user may still expect the other agents' worktrees untouched — verify the carve-out explicitly ("cleanup now, but don't change anything in X's worktree"). Never `rm`, `mv`, stage, or commit inside another agent's worktree; read-copies out of it are fine.

- **Docs consolidation convention (dated reports at repo root):** When dated reports (ARCHITECTURE_VERIFICATION_*, FULL_ARCHITECTURE_*, DOGFOOD_*, LEGACY_RUNTIME_CLASSIFICATION, AUDIT_TRAIL_*, SESSION_SUMMARY, README.html, loopx receipts) pile up at root, consolidate to `docs/history/` and do all three the user expects: (1) move working copies with a forward-pointer line at the top naming the current review doc, (2) zip the originals to `_archive_YYYY-MM-DD/docs_history_YYYY-MM-DD.zip`, (3) update `FIB_STATION_README.md` (and moved architecture docs) with a repository-map section pointing to the new location, the archive, `todo.md`, and the current review. Never just move them — the pointers and the zip are part of the deliverable.

## Reference
- `references/scripts-audit-pattern.md` — detailed audit checklist with commands
- `references/scripts-scripts-duplication-2026-08-05.md` — scripts/scripts/ duplication audit findings and archival recommendations
- `cron-scripting-patterns` → `references/cron-workdir-retarget-2026-08-05.md` — empty hermes/scripts → point workdir at Desktop overhaul
- `references/desktop-app-slowness-state-db-bloat-2026-07-21.md` — SQLite state.db VACUUM pattern, session dump pruning, chrome-debug cleanup (in hermes-process-diagnostics skill)
