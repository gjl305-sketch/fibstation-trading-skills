---
name: github-workflows
description: "Complete GitHub operations: authentication, PR lifecycle, code review, issue management, repository operations. Covers gh CLI and curl+token fallback for every operation."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
category: github
metadata:
  hermes:
    tags: [GitHub, PRs, Issues, Code-Review, Authentication, Repositories, CI/CD, gh-cli]
    related_skills: []
---

# GitHub Workflows

Complete guide for all GitHub operations from an AI agent. Every section shows the `gh` CLI path first, then the `git` + `curl` fallback for machines without `gh`.

## Prerequisites

### Auth Detection (Run First)

```bash
if command -v gh &>/dev/null && gh auth status &>/dev/null; then
  AUTH="gh"
else
  AUTH="git"
  if [ -z "$GITHUB_TOKEN" ]; then
    if _hermes_env="${HERMES_HOME:-$HOME/.hermes}/.env"; [ -f "$_hermes_env" ] && grep -q "^GITHUB_TOKEN=" "$_hermes_env"; then
      export GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" "$_hermes_env" | head -1 | cut -d= -f2 | tr -d '\n\r')
    elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
      export GITHUB_TOKEN=$(grep "github.com" ~/.git-credentials | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|')
    fi
  fi
fi

REMOTE_URL=$(git remote get-url origin)
OWNER_REPO=$(echo "$REMOTE_URL" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
OWNER=$(echo "$OWNER_REPO" | cut -d/ -f1)
REPO=$(echo "$OWNER_REPO" | cut -d/ -f2)
```

### Extracting Owner/Repo from Git Remote

```bash
REMOTE_URL=$(git remote get-url origin)
OWNER_REPO=$(echo "$REMOTE_URL" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
OWNER=$(echo "$OWNER_REPO" | cut -d/ -f1)
REPO=$(echo "$OWNER_REPO" | cut -d/ -f2)
```

---

## 1. Authentication Setup

See `references/auth-setup.md` for the full authentication guide including:
- HTTPS with Personal Access Token
- SSH key authentication
- gh CLI login (browser and token-based)
- Token extraction from git credentials
- Troubleshooting common auth failures

### Quick Setup (gh CLI)

```bash
gh auth login          # Interactive browser login
gh auth setup-git      # Set up git credentials through gh
```

### Quick Setup (git-only, no gh)

```bash
git config --global credential.helper store
# Then do a test operation — git will prompt for credentials
# Username: <github-username>
# Password: <personal access token>
git ls-remote https://github.com/<username>/<any-repo>.git
```

---

## 2. Pull Request Workflow

### Branch, Commit, Push

```bash
git fetch origin
git checkout main && git pull origin main
git checkout -b feat/add-user-authentication

# Make changes, then:
git add src/auth.py tests/test_auth.py
git commit -m "feat: add JWT-based user authentication

- Add login/register endpoints
- Add User model with password hashing
- Add unit tests for auth flow"

git push -u origin HEAD
```

### Create PR

**With gh:**
```bash
gh pr create \
  --title "feat: add JWT-based user authentication" \
  --body "## Summary
Adds login and register API endpoints.

## Test Plan
- [ ] Unit tests pass

Closes #42"
```

**With curl:**
```bash
curl -s -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/$OWNER/$REPO/pulls \
  -d '{
    "title": "feat: add JWT-based user authentication",
    "body": "## Summary\nAdds login and register API endpoints.\n\nCloses #42",
    "head": "'"$BRANCH"'",
    "base": "main"
  }'
```

### Monitor CI

```bash
gh pr checks --watch    # Poll until complete

# Or manually:
SHA=$(git rev-parse HEAD)
curl -s -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/commits/$SHA/status
```

### Merge

```bash
gh pr merge --squash --delete-branch

# Or with curl:
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/pulls/$PR_NUMBER/merge \
  -d '{"merge_method": "squash"}'
```

See `references/pr-templates.md` for PR body templates (bugfix, feature).

---

## 3. Code Review

### Local Review (Pre-Push)

```bash
git diff main...HEAD --stat     # Scope
git diff main...HEAD            # Full diff

# Check for issues:
git diff main...HEAD | grep -n "print(\|console\.log\|TODO\|FIXME\|HACK\|XXX"
git diff main...HEAD | grep -in "password\|secret\|api_key\|token.*=\|private_key"
```

### Review a PR on GitHub

```bash
gh pr view 123
gh pr diff 123

# Check out locally:
gh pr checkout 123
# or: git fetch origin pull/123/head:pr-123 && git checkout pr-123
```

### Leave Inline Comments

```bash
HEAD_SHA=$(gh pr view 123 --json headRefOid --jq '.headRefOid')
gh api repos/$OWNER/$REPO/pulls/123/comments \
  --method POST \
  -f body="This could be simplified with a list comprehension." \
  -f path="src/auth/login.py" \
  -f commit_id="$HEAD_SHA" \
  -f line=45 \
  -f side="RIGHT"
```

### Submit Formal Review

```bash
gh pr review 123 --approve --body "LGTM!"
gh pr review 123 --request-changes --body "See inline comments."
```

### Review Checklist

- **Correctness**: Edge cases, error paths, graceful failures
- **Security**: No hardcoded secrets, input validation, SQL injection, XSS
- **Code Quality**: Clear naming, DRY, single responsibility
- **Testing**: New paths tested, happy + error cases
- **Performance**: No N+1 queries, appropriate caching
- **Documentation**: Public APIs documented, README updated

See `references/review-output-template.md` for the structured review format.

---

## 4. Issue Management

### View & Search

```bash
gh issue list
gh issue list --label "bug" --state open
gh issue view 42
```

### Create

```bash
gh issue create \
  --title "Login redirect ignores ?next= parameter" \
  --body "## Steps to Reproduce
1. Navigate to /settings while logged out
2. Get redirected to /login?next=/settings
3. Log in
4. Redirected to /dashboard" \
  --label "bug,backend" \
  --assignee "username"
```

### Manage

```bash
gh issue edit 42 --add-label "priority:high,bug"
gh issue edit 42 --add-assignee username
gh issue comment 42 --body "Investigated — root cause is in auth middleware."
gh issue close 42 --reason "not planned"
gh issue reopen 42
```

### Triage Workflow

1. `gh issue list --label "needs-triage" --state open`
2. Read and categorize each issue
3. Apply labels and priority
4. Assign if the owner is clear
5. Comment with triage notes

See `references/issue-templates.md` for bug report and feature request templates.

---

## 5. Repository Management

### Clone

```bash
gh repo clone owner/repo-name
git clone https://github.com/owner/repo-name.git
```

### Create

```bash
gh repo create my-new-project --public --clone
# or from existing dir:
gh repo create my-project --source . --public --push
```

### Fork & Sync

```bash
gh repo fork owner/repo-name --clone
# Keep fork in sync:
gh repo sync $GH_USER/repo-name
# or: git fetch upstream && git merge upstream/main && git push origin main
```

### Releases

```bash
gh release create v1.0.0 --title "v1.0.0" --generate-notes
gh release list
```

### GitHub Actions

```bash
gh workflow list
gh run list --limit 10
gh run view <RUN_ID> --log-failed
gh run rerun <RUN_ID> --failed
```

### Secrets

```bash
gh secret set API_KEY --body "your-secret-value"
gh secret list
```

### Branch Protection (curl only)

```bash
curl -s -X PUT \
  -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/repos/$OWNER/$REPO/branches/main/protection \
  -d '{
    "required_status_checks": {"strict": true, "contexts": ["ci/test"]},
    "required_pull_request_reviews": {"required_approving_review_count": 1}
  }'
```

See `references/repo-management-reference.md` for the full API cheatsheet and Windows git pitfalls.

---

## 6. Bulk Operations

```bash
# Close all issues with a label
gh issue list --label "wontfix" --json number --jq '.[].number' | \
  xargs -I {} gh issue close {} --reason "not planned"

# List all open PRs by you
gh pr list --author @me --state open
```

---

## Quick Reference

| Action | gh | curl endpoint |
|--------|-----|--------------|
| Clone | `gh repo clone o/r` | `git clone` |
| Create PR | `gh pr create ...` | `POST /repos/{o}/{r}/pulls` |
| Review PR | `gh pr review N --approve` | `POST /repos/{o}/{r}/pulls/N/reviews` |
| List issues | `gh issue list` | `GET /repos/{o}/{r}/issues` |
| Create issue | `gh issue create ...` | `POST /repos/{o}/{r}/issues` |
| Create release | `gh release create v1.0` | `POST /repos/{o}/{r}/releases` |
| Set secret | `gh secret set KEY` | `PUT /repos/{o}/{r}/actions/secrets/KEY` |
| Rerun CI | `gh run rerun ID` | `POST /repos/{o}/{r}/actions/runs/ID/rerun` |

---

## Common Pitfalls

1. **GitHub disabled password auth** — use personal access tokens, not passwords
2. **Token lacks `repo` scope** — regenerate with correct scopes
3. **Stale cached credentials** — `git credential reject` then re-authenticate
4. **SSH port 22 blocked** — add `Host github.com` with `Port 443` to `~/.ssh/config`
5. **Multiple GitHub accounts** — use SSH with different keys per host alias
6. **gh not installed + no sudo** — use git-only Method 1 (no installation needed)
7. **PR checks stuck** — check if branch protection requires specific context names
8. **Wrong merge method** — squash is cleanest for feature branches; merge preserves history
