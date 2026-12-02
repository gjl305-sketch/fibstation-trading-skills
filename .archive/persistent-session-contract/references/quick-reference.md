# Persistent Session Contract — Reference

## What goes in the contract vs memory vs shared-notes

| Where | What | When |
|-------|------|------|
| `contracts/session-YYYY-MM-DD-HHMM.md` (this skill) | File-by-file status: path, repo, branch, commit, PR URL, desktop worktree, line_refs freshness | Mid-session, every file mutation, end of session |
| `memory tool (target=memory)` | Compact durable facts — env paths, ports, service names | When a fact is durable enough to survive any session |
| `shared-notes.md` (cross-agent log) | "What happened this session" narrative | End of session |
| `memories/<topic>.md` | Long-form session-specific detail | When too long for memory |

## Trigger checklist — when to refresh a contract row

Refreshing means: re-checking the file exists, re-running the verification command from the parent skill, updating the row.

- [ ] After `git add` / `git commit` / `git push` / `git checkout -b`
- [ ] After `write_file` (the line numbers in the diff are stale immediately)
- [ ] After `[run]` from a subagent that touched the repo
- [ ] Before saying "done", "ready", "pushed", "PR open" in chat
- [ ] Before `rm` / `mv` / `del` / `format` of any file in the contract
- [ ] When user pushes back on any claim ("i don't see this", "where's the diff", "this isn't right")

## What's a "file" vs a "claim"

Examples of rows vs prose that have caused re-work:

| BAD (free-text claim) | GOOD (contract row) |
|----------------------|---------------------|
| "I committed the scalper" | `commit: 1d0fa33 on feat/congress-ranking-ai-overlay, pushed to origin` |
| "PR is open" | `pr: manual link only (gh unauthenticated), URL works for one-click creation` |
| "The Desktop folder is the working tree" | `desktop_worktree: C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\ (NOT a git repo, files exist for review only)` |
| "Lines 339-363 in ruthless-momentum-scalper.py" | `line_refs: stale: rewritten at 2026-07-23 12:13 CT, re-grep to confirm` |
| "All services running" | Subsystem status table with port, process, status, last verified |

## Multi-repo convention for THIS install

The Hermes trading system has three repos active simultaneously in any session that touches both trading and the dashboard:

| Repo root | What it tracks | Origin |
|-----------|----------------|--------|
| `C:\Users\germi\AppData\Local\hermes\.git` | profile config, scripts, `.env`, cron jobs | Often no remote. Local-only master branch. **Broken in 2026-07-23 session: master has 0 commits** — must be fixed before push. |
| `C:\Users\germi\OneDrive\Desktop\fib-station-main\.git` | dashboard `index.html`, moomoo-desk.html, server.py | `gjl305-sketch/fib-station-v2` on GitHub. |
| `C:\Users\germi\Desktop\<working-tree-folder>\` | **NOT a repo.** Plain copy of files for user visual review. | n/a — never `git add` here. |

When the dashboard `index.html` needs to ship to GitHub → use the fib-station repo.
When a trading `*.py` needs to be tracked → use the Hermes repo (after fixing master).
When the user wants to "review the diff" before commit → copy to `~/Desktop/<topic>-<date>/` and point them there.

## Quick verification commands

```bash
# File exists
test -f "<path>" && echo "EXISTS" || echo "MISSING"

# Content actually present (not in agent's memory of the file)
grep -n "<unique_marker_string>" "<path>"

# Git status from the right repo
cd "<repo_root>" && git status --short

# Branch tracking
cd "<repo_root>" && git rev-parse --abbrev-ref HEAD
cd "<repo_root>" && git rev-parse --abbrev-ref --symbolic-full-name @{u}

# Last commit hash
cd "<repo_root>" && git log -1 --format='%H %s'

# Branch on remote?
cd "<repo_root>" && git ls-remote --heads origin "<branch>"

# gh CLI auth
gh auth status 2>&1 | head -3
```

## Pinning behavior this skill enforces

When in doubt whether a file modification landed:

1. Run the file-exists check
2. Run the content check (grep for the unique marker — not the file path)
3. Run the git status in the repo root you claim
4. If the user asks "did X happen", answer only after these four
5. The contract is the answer source. Free text is the human-summarized version.

This is what honest looks like.
