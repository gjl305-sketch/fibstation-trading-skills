# Multi-platform Deployment Triage

Audit checklist before editing anything when a user asks to "fix deployments" with vague scope.

## Stop — inspect configs first

Never apply a fix before identifying which service, which file, and which concrete contradiction exists. A vague "fix vercel, cloudflare and fly" without error logs requires inspection, not assumption.

## Visible contradictions to check

- `fly.toml`: `memory` vs `memory_mb` conflict; `processes` array must match `[[vm]]` processes; `memory` string form (`'1gb'`) conflicts with numeric `memory_mb`. Resolve by aligning both to the same unit/value.
- `wrangler.jsonc`: `name` must match the target script; `durable_objects` bindings must be exported from `main`; migrations must be unique per worker; service bindings (`CENTRAL`, `ALPACA*`) must point to deployed services.
- `vercel.json`: if missing, there is no Vercel build target; create only after confirming which project (central agent, frontend, or worktree) needs it.

## Minimal clarification (lazy path)

When instructions are ambiguous, ask exactly three things, no essays:
1. Which service/workers are broken (names or URLs)?
2. What's the error message or log line?
3. Which config file is the target (fly.toml, wrangler.jsonc, vercel.json)?

Do not invent a `vercel.json`, redeploy a worker, or rotate tokens until the error is visible.

## Concrete fixes (applied 2026-09-20)

When the three errors from the session occur together:
- `fly.toml`: remove conflicting `memory = '1gb'` when `memory_mb = 256` exists; keep numeric form and align `processes` in both `http_service` and `[[vm]]`.
- `wrangler versions upload` missing entry-point: create `wrangler.toml` (`main = "src/index.ts"`, `name`, `compatibility_date`, `compatibility_flags`) as a backup even when `wrangler.jsonc` exists — `versions upload` reads `.toml` differently than `deploy` reads `.jsonc`.
- `vercel.json` missing: create with `version: 2`, `buildCommand`, `outputDirectory`, `installCommand` matching the actual entry (`frontend/dist` for the worktree frontend).
- Vercel blocked on `dev@jprofit.local`: fix `git config user.email` to match the GitHub account (`gjl305@gmail.com`) in both `.git/config` and the worktree; historical `dev@jprofit.local` commits still require a Vercel-side allow or an amend/rebase to fully unblock.

## Asset too large (node_modules included)

`wrangler deploy` or `wrangler versions upload` fails with:
`Asset too large ... /node_modules/workerd/bin/workerd ... 127 MiB`

Root cause: assets directory scans the repo root and includes `node_modules/`.
Fix: create `.wranglerignore` (one per cloudflare dir) with:
```
node_modules/
.git/
.worktrees/
dist/
```
Do NOT add a global `assets` config pointing to `.`; if `assets` is needed, point `directory` at `dist/` only. Reference `node_modules` dependencies in `package.json`, not in upload.

## Pitfalls

- A nested `Desktop/` directory can form inside `.worktrees/dynamic-focused-dashboard/` during incorrect `write_file` relative paths; clean with `rm -rf` before confirming fixes.
- Never claim a deploy fix complete without running `cat` on the target file after the edit; `pwd` errors in nested directories hide missing files.

## Verification before claiming done

For each platform:
- Fly: `cat fly.toml | grep -E 'memory|processes'` shows aligned values.
- Cloudflare: `npx wrangler deploy --dry-run` exits 0; `wrangler.jsonc` passes `wrangler types --check`.
- Vercel: `vercel.json` exists with `builds` or `rewrites` matching the actual entry point (`frontend/`, `central/`, `.worktrees/`).
