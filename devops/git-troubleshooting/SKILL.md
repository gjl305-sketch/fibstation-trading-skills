---
name: git-troubleshooting
description: Git push/pull troubleshooting -- covers PAT auth, force-push strategies, GitHub API direct push fallback, and common error patterns. Use when git push fails due to corrupt refs, non-fast-forward rejections, or security scanner blocks.
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [git, troubleshooting, github, pat, force-push]
---

# Git Troubleshooting

## Common Failures & Fixes

### 1. PAT Authentication
```bash
git remote set-url origin https://<PAT>@github.com/<owner>/<repo>.git
# Test: git ls-remote origin
```

### 2.5 Stuck index.lock (Windows)

```bash
# If rm fails with "Device or resource busy":
# 1. Close IDE/file explorer/antivirus handles on the repo
# 2. If no commits yet: rm -rf .git && git init (fresh start)
# 3. If commits exist: wait for owning process to exit, then rm .git/index-lock
# Do NOT use Python shutil.rmtree — Windows won't release handles mid-process
```
```bash
git fetch origin
git reset --hard origin/main
# OR force push (careful):
git push --force-with-lease origin main
# Last resort:
git push --force origin main
```

### 3. GitHub API Direct Push Bypass
When local git is corrupt, push directly via GitHub API:
1. Read PAT from git config URL
2. `GET /repos/{owner}/{repo}/git/ref/heads/main` → get latest commit SHA
3. `POST /repos/{owner}/{repo}/git/blobs` → per file
4. `POST /repos/{owner}/{repo}/git/trees` → assemble tree with file SHAs
5. `POST /repos/{owner}/{repo}/git/commits` → create commit
6. `PATCH /repos/{owner}/{repo}/git/refs/heads/main` → update ref

This bypasses local git entirely.

### 3.5 Push hangs / times out (exit 124/130) or stalls after "Writing objects"

Suspect **payload size, not network or auth**, whenever the remote branch does not exist
or the local branch accumulated tracked runtime junk. Git must POST every object the
remote lacks, including blobs in the branch's *history* — a checkout that looks small can
be hundreds of MB. Do not keep retrying with bigger timeouts; measure first:

```bash
git count-objects -vH                                    # size-pack / count
git ls-tree -r -l HEAD | awk '{s+=$4} END {printf "%.2f MB / %d?!\n", s/1048576, NR}'
git ls-tree -r -l HEAD | awk '$4 > 1000000 {printf "%8.2f MB  %s\n", $4/1048576, $5}' | sort -rn | head -20
```

Tuning `http.postBuffer` / `lowSpeedLimit` does NOT fix this — it only fails later.

**Fix A — share the code without the history (no working-tree mutation).** Build a
snapshot commit whose parent is the remote's head, using a throwaway index:

```bash
J="$LOCALAPPDATA/Temp/snap"; mkdir -p "$J"
git ls-tree -r --name-only HEAD | grep -E '<junk paths, e.g. logs/|\.jsonl$|\.db$>' > "$J/exclude.txt"
git ls-tree -r --name-only HEAD | grep -vxFf "$J/exclude.txt" > "$J/keep.txt"
GIT_INDEX_FILE="$J/idx" git add --pathspec-from-file="$J/keep.txt"   # paths + parent dirs
T=$(GIT_INDEX_FILE="$J/idx" git write-tree)
C=$(GIT_INDEX_FILE="$J/idx" git commit-tree "$T" -p "$(git rev-parse origin/main)" -m "snapshot: <what> (code only)")
git branch snapshot/$(date +%F) "$C" && git push origin snapshot/$(date +%F)
```

Rules: never `git reset`/`checkout`/`clean` to achieve this; pass `GIT_INDEX_FILE=` per
command (an `export` leaks into later git calls in the same shell and they will silently
use the temp index — `unset GIT_INDEX_FILE` after); name the branch for what it is
(`snapshot/<date>`), never reusing the real branch name for rewritten history.

**Fix B — stop the bleeding on the live checkout:** `git rm -r --cached --quiet
--ignore-unmatch --pathspec-from-file="$J/exclude.txt"` plus matching `.gitignore` rules so
`git add` cannot re-add them. Files stay on disk; runtime regenerates them.

**Fix C — actually fix the branch (destructive; get the user's OK):** `git filter-repo
--path <junk> --invert-paths`.

### 4.5 "Invalid username or token" while `gh auth status` looks fine

A stale `GITHUB_TOKEN`/`GH_TOKEN` in the environment outranks the `gh` keyring
login, so push fails with a password-auth error even though a valid session
exists. `gh auth status` reports the invalid env token AND a working keyring
account (marked inactive) — read all of its output, not just the first line.

```bash
unset GITHUB_TOKEN GH_TOKEN && gh auth status   # keyring account becomes active
unset GITHUB_TOKEN GH_TOKEN && git push -u origin <branch>
```

Verify the dead var is really gone rather than trusting the unsetting:
`echo "[${GITHUB_TOKEN:-unset}]"`. Do not burn time re-authenticating or
editing the remote URL; the credential was never the problem.

### 4.6 "Regression" that is actually another agent's commit

When a full-suite run shows NEW failures you did not cause, check for a concurrent
committer before debugging your own diff:

```bash
git log --oneline -4                    # did someone commit ON TOP of your branch?
git show --stat <their-sha> | tail -6    # what did they touch?
git show --stat <your-sha> | grep <their-file> || echo "not mine"
```

`git diff` of the working tree does NOT show this: their commit is already in
HEAD history. Only `git log` reveals that the baseline moved mid-session. Red
tests introduced by another agent in the same working tree are their pending
work, not your regression — report them separately and never "fix" them by
editing their files, which converts a coordination problem into a merge conflict.

### 4. Permission denied (publickey)
```bash
# Switch to HTTPS:
git remote set-url origin https://github.com/<owner>/<repo>.git
```

### 6. Git Push Timeout / Auth Failure

When `git push` times out or fails with auth errors:

**Option A — gh CLI web auth (recommended):**
```bash
gh auth login --web
# Follow the printed URL and enter the one-time code in browser
# Then retry: git push
```

**Option B — PAT in remote URL:**
```bash
git remote set-url origin https://<PAT>@github.com/<owner>/<repo>.git
```

**Option C — GitHub API direct push (bypasses local git entirely):**
See section 3 above for the blob/tree/commit/ref API sequence.

**Note:** If `gh auth login --web` times out before the user completes the auth, the code is still valid — just re-run the command and use the same code within its expiry window.
