---
name: persistent-session-contract
description: Maintain a persistent contract file that maps session files → their repos → their commit procedures, so the next session can resume work without losing hours to "where do these files actually live?" Search the conversation for "/self-improving-agent", "what changed", "where is X", "commit and push", "open PR", or "review diff". Use when files live across multiple repos, when a session ends with files staged but not pushed, when you discover "the file I edited isn't even in this repo", or when the user says "i still don't see these changes" meaning commits/PRs aren't where expected. Load before any multi-repo file work that needs to survive session boundaries.
---

# Persistent Session Contract

## Why this skill exists

The user has on-disk artifacts that the next session can keep working with, but only if the agent knows **where they live**. Across this repo's two working trees (Hermes trading system, Fib Station dashboard) and the user's habit of "create working tree copies on my desktop", it's easy for an agent to:

- Edit files in the wrong repo and "commit" locally on a different `master` branch that the next session can't push to
- Report "PR created" when `gh` is unauthenticated and the PR URL was hand-made
- Give line numbers from one write of a file even though a later rewrite shifted them
- Claim desktop working-tree copies are committed when only the dashboard repo's `index.html` was

The fix is one file per session that captures the exact (path, repo, commit-status, PR-URL) for every file the session touched. The next session loads it. No re-discovery.

## When to write or update

- **Opening of a session** — if the previous session ended with files modified, there's a working tree copy to review
- **Before claiming "done"** — any sentence containing "PR created", "pushed", "committed", "all set" must reference a contract row, not a free-text claim
- **When the user pushes back** — "i still don't see these changes anywhere", "this isn't right", "where's the diff" → the contract is wrong; fix it before arguing
- **At session end** — append a row for every file touched

## File location and naming

`C:\Users\germi\AppData\Local\hermes\profiles\<active-profile>\contracts\session-YYYY-MM-DD-HHMM.md` — append-only Markdown table, one row per file.

Columns (always these, in this order):

| Field | Example | Why it matters |
|-------|---------|----------------|
| `file` | `profiles/hermes-trading/scripts/ruthless-momentum-scalper.py` | Absolute or repo-relative path as the user would type it |
| `repo` | `C:\\Users\\germi\\AppData\\Local\\hermes\\.git` (broken, no commits) OR `C:\\Users\\germi\\Desktop\\fib-station-main\\.git → origin: gjl305-sketch/fib-station-v2` | The agent must know which `.git` will pick it up |
| `branch` | `feat/congress-ranking-ai-overlay` (pushed) OR `master` (broken, 0 commits) | Whether the change is remote or local-only |
| `commit` | `1d0fa33 feat: replace Pelosi spotlight...` OR `n/a (not committed)` | The exact commit hash so the next session can `git show <hash>` |
| `pr` | `https://github.com/.../pull/1` OR `manual link: https://github.com/.../pull/new/feat-...` (gh unauthenticated) OR `n/a` | Whether the PR was actually opened or just a URL string |
| `desktop_worktree` | `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\` (files exist, NOT committed) | If a `~\\Desktop\\...\\trading-system-overhaul-YYYY-MM-DD\\` folder was created, list it so the user can review-diff |
| `compile_check` | `npm run build passed` OR `pending` OR `n/a` | The build/test signal for HTML/JS edits — did the user see a green check or not? |
| `line_refs` | `place_market_sell: grep returned 0 hits (already removed)` OR `n/a` | Don't keep stale line numbers. Mark them stale if file was rewritten. |

## Non-negotiable rules

### 0. NEVER permanently delete user files — always archive first

**User correction (2026-08-04)**: "dont permanently delete anything put in an archive on desktop"

When removing stale files, launchers, or old copies: **move them to `C:\Users\germi\Desktop\archive-stale-<description>\`** with a date suffix. NEVER use `rm -rf` on user-created files. The user may need them for reference, rollback, or context.

**Pattern**:
```bash
mkdir -p /c/Users/germi/Desktop/archive-stale-YYYY-MM-DD
mv /c/Users/germi/Desktop/stale-file.bat /c/Users/germi/Desktop/archive-stale-YYYY-MM-DD/stale-file.bat.archived-YYYY-MM-DD
```

**Why**: The user lost trust when I deleted `Desktop/fib-station-main` without archiving. Even if the directory was "wrong" or "stale", the user wants a safety net. Archive first, then confirm deletion is OK.

### 1. The contract is the source of truth, not the agent's prose

If a row says `pr=manual link (gh unauthenticated)`, do not claim in chat "PR is open". The user can verify the URL themselves; your prose is not authoritative.

### 2. Update the contract after every disk mutation

`git init`, `git checkout -b`, `git add`, `git commit`, `git push`, `git status` — each is a row refresh, not optional.

### 3. When line numbers are stale, write "stale" — don't re-grep

If the file has been rewritten (e.g., from a `write_file` of 30KB that lost the old line structure), no amount of re-greping recovers the old numbers. Write `line_refs=stale: file rewritten after edit, re-grep to confirm`.

### 4. Multi-repo is the norm, not an edge case

In this install there are at least three git roots active at once when a session touches the trading system (repo map corrected 2026-08-04 — an earlier copy of this skill claimed `fib-station-main` was the app; the actual current layout is below):

- `C:\Users\germi\AppData\Local\hermes\.git` — Hermes trading infra (profile config, scripts, `.env`). Often the `master` branch is broken with 0 commits because something earlier ran `git init` and never committed; check `git log --oneline -5` first, and if you see "no commits yet", the repo can't accept a push — that fact goes in the contract.
- `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\` — **the live Fib Station app.** This IS a git repo on branch `feat/trading-overhaul`, origin `gjl305-sketch/fib-station-v2`. The user confirmed 2026-08-04: "trading-system-overhaul-2026-07-23 ... is the main app directory." Contains `cloudflare-harness/`, `copilot-runtime/`, `scripts/`, and all scalpers.
- `C:\Users\germi\OneDrive\Desktop\...\fib-station-main\` — **STALE mirror, weeks behind.** Do NOT copy from it over a fresh repo (see Rule 7). Use only as an upstream fallback if the local app is gone.
- `C:\Users\germi\fibstation\` — a SEPARATE Next.js/CopilotKit harness scaffold, NOT the app. Check it as a candidate, don't assume.

**Before declaring ANY file or directory "missing", "deleted", or "stale", do git forensics first.** The file may exist on a branch you are not checked out on. This repo's app lived on `feat/trading-overhaul`, recoverable with `git fetch origin` + `git checkout feat/trading-overhaul`. Declaring it lost without checking cost the user's trust (2026-08-04).

**Pitfall: orphan / divergent branch history blocks PR creation.** A branch pushed to GitHub may have NO common ancestor with `main` (separate history, e.g. the repo was re-created or force-pushed). `gh pr create` then fails with "The <branch> branch has no history in common with <base>". This is a pre-existing repo condition, not a mistake in your commit — commit and push still succeed. Do NOT force-merge or rewrite history to force the PR; report it and ask which base/approach the user wants.

### 5. Status verbs must match what actually happened

Use exactly:

- `committed` — `git log` shows a hash on the relevant branch
- `pushed` — `git ls-remote` shows the branch on origin, OR `git push` exit code was 0
- `PR opened via gh` — the `gh pr create` exit code was 0 and `gh pr list` shows it
- `PR ready, manual link only` — branch is pushed but `gh` is unauthenticated; user must click the URL
- `not committed` — file was edited but `git add` was not called, or `git` is broken
- `pending` — work in progress, will continue

Do not invent verbs like "should be" or "ready" — they are optimism dressed as fact.

### 6. NEVER copy a stale backup over a live repo (2026-08-04)

**User correction**: "thats not the right files bro ... you literally deleted 2 weeks of work". The agent copied a weeks-old `OneDrive\...\fib-station-main\` over the fresh working tree, silently erasing 2 weeks of committed work that git could not recover because the overwrite replaced the clean checkout.

**Rules:**
- Before copying any "backup" or alternate mirror over a git working tree, verify the target has commits: `git log --oneline -3` in the DESTINATION repo. If the destination already has recent commits (this session, correct branch), do NOT overwrite it from a stale source.
- Prefer `git fetch origin` + `git checkout <branch>` to restore a live repo — git recovers committed work; copying a stale directory does not.
- If you must move data in, use `git checkout` / `git stash apply`, never `cp -r` / `robocopy` from a stale mirror over a clean tree.
- When two copies of the same project exist (Desktop live vs OneDrive stale), check timestamps AND git branch/HEAD before deciding which is authoritative. Stale = older HEAD on a divergent/old branch.
- Treat `fibstation-app/`, `decision_log.jsonl.hermes-logs`, and similar stray copies I create mid-session as scratch — keep them untracked, never merge them into the canonical app repo without checking.

## Pitfall: parent `.git` swallows child `git add` (the "i still don't see these changes" trap)

When the user asks for a `cp` working tree under `~/Desktop/`, the Git repo found by `git add .` is the **nearest ancestor `.git` directory**, not a fresh repo created by `git init .`. Symptoms that all mean "the parent repo ate your command":

- `fatal: Unable to create .git/index.lock: File exists.` → parent already has a lock, the lock is not from your process
- `git status` shows 60+ untracked files that are not yours (`.claude/`, `.bash_history`, etc.) → you ran git from the user home, not the project dir
- `git init` in a subfolder silently succeeds but the new repo is empty because everything was already added to the parent
- `git push` returns "Repository not found" even though `git remote -v` looks correct → you're pushing to the parent's remote, not yours

**Fix sequence when the user says "create working tree copies on my desktop" or asks to commit multi-repo files:**

1. `cd <abs/path/to/working/tree>` BEFORE any git command. Confirm with `git rev-parse --show-toplevel`.
2. If `git rev-parse --show-toplevel` returns the **wrong** path (e.g. `C:/Users/germi/AppData/Local/hermes` when you meant `C:/Users/germi/Desktop/<topic>/`), you are in the parent repo. `cd` into the correct dir.
3. Check `ls -la .git` exists in the intended dir. If not, `git init -b main` first, then `git remote add origin <url>`.
4. If a stale lock blocks `git add` in a subfolder of a parent that has its own `.git`, the only safe fix is to operate on the parent's repo with explicit pathspecs (`git add path/to/file`), not `git add .` from the subfolder.
5. The `~/Desktop/<working-tree-folder>/` pattern is for **visual review by the user**, not git tracking. The contract must say so explicitly so the next session doesn't claim "I committed it" when the only thing that happened was a `cp`.

**Symptom → cause → fix table for the most common session-2026-07-23 errors:**

| User report | Likely cause | Fix |
|------------|--------------|-----|
| "i still don't see these changes anywhere" | Files committed in repo A but user looked in repo B, or committed in parent repo with wrong pathspec | List `git log -1 --name-only --format=` for the actual commit; verify with `ls` in the working tree the user named |
| "git is stuck" / "fatal: index.lock exists" | Stale lock from interrupted prior run, or parent repo intercepting | `rm -f <abs/path>/.git/index.lock`; confirm `git rev-parse --show-toplevel` |
| "all my files are untracked in a repo I just initialized" | `git init` ran in wrong dir (e.g. on `~` not on the project) | `cd <abs/path>` first, then `git init`, then `git status` to confirm scope |
| "pushed but remote shows nothing" | Pushed to a fresh repo with no remote configured (commits exist locally only) | `git remote -v` then `git remote add origin <url>` then `git push -u origin <branch>` |
| "the file I edited isn't even in this repo" | Edit went to path X, but X is a symlink or subfolder of a different repo | `ls -la <path>` then `realpath <path>` to see which `.git` is the actual parent |

## Verification workflow before claiming "done"

Run these in order, capture each output in the contract row:

```bash
# 1. Confirm file actually exists at the path you claim
ls -la "<abs/path>"

# 2. Confirm the right repo will see it
cd "<repo_root>" && git status --short

# 3. Confirm the change is in the file (not in your memory of the file)
grep -n "<unique_marker>" "<abs/path>"

# 4. Confirm it's on the right branch and committed
cd "<repo_root>" && git log --oneline -3

# 5. Confirm it reached remote
git ls-remote --heads origin "<branch>" | head -1
```

If any of these fail, the contract row says so. Don't move on to "PR created" until step 4 passes for the right branch.

## Sample contract entry

```
| file | repo | branch | commit | pr | desktop_worktree | compile_check | line_refs |
|------|------|--------|--------|----|-----------------|---------------|-----------|
| profiles/hermes-trading/scripts/ruthless-momentum-scalper.py | C:\\Users\\germi\\AppData\\Local\\hermes\\.git → broken (0 commits, master) | master | not committed | n/a | C:\\Users\\germi\\Desktop\\trading-system-overhaul-2026-07-23\\ruthless-momentum-scalper.py | n/a | stale: file rewritten by write_file at 2026-07-23 19:33 CT — re-grep "place_limit_sell" to find new line |
| Desktop\\fib-station-main\\index.html | C:\\Users\\germi\\Desktop\\fib-station-main\\.git → origin/gjl305-sketch/fib-station-v2 | feat/congress-ranking-ai-overlay | 1d0fa33 feat: replace Pelosi spotlight... | manual link only (gh unauthenticated): https://github.com/gjl305-sketch/fib-station-v2/pull/new/feat/congress-ranking-ai-overlay | C:\\Users\\germi\\Desktop\\trading-system-overhaul-2026-07-23\\index.html | npm run build passed (vite, 4 modules, dist 358KB) | Pelosi Spotlight: line 793-825 (now Congress Performance ranking) |
```

## When not to do this

- The session is a single-line edit and the user will check the diff themselves
- The user explicitly says "don't write any contract files"
- Memory is at the cap and the user has not opted into compression for this class of file (write to `memories/` instead of `contracts/`)

## Companion skills

- `hermes-process-diagnostics` — verify the user's process tree before any destructive action, same diagnostic-first mindset
- `git-troubleshooting` — git push/correlation failures during the contract commit
- `memory-management-policy` — the file-vs-memory decision; contracts always live in files (they are state, not facts)
- `caveman-commit` — generates the contract-row commit message in conventional format
