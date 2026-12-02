# Deploy verification — Cloudflare desk Workers

Use when deploying or auditing a Worker whose live state must match `wrangler.jsonc`.
Run commands from the Worker directory so Wrangler picks up the config.

## Local preflight

```bash
npx wrangler types --check          # generated worker-configuration.d.ts matches config
npm run typecheck                   # or tsc -p tsconfig.json
npx wrangler deploy --dry-run       # resolves bindings and exports without publishing
```

`--dry-run` prints every binding Wrangler resolves; use it to catch a class or namespace mismatch before upload.

## Live state

```bash
env -u CLOUDFLARE_API_TOKEN npx wrangler deployments list --json
env -u CLOUDFLARE_API_TOKEN npx wrangler versions view <version-id> --json
env -u CLOUDFLARE_API_TOKEN npx wrangler secret list
env -u CLOUDFLARE_API_TOKEN npx wrangler d1 migrations list <database> --remote
env -u CLOUDFLARE_API_TOKEN npx wrangler workflows list
```

`versions view --json` fields to compare against config:

- `resources.bindings[]` — `name`, `type`, plus `class_name` / `database_id` / `index_name` / `workflow_name` / `text`.
- `resources.script_runtime.migration_tag` — must equal the last `migrations[].tag` in `wrangler.jsonc`.
- `resources.script.named_handlers[]` — must include every DO/Workflow class exported by the source.

Pitfalls:

- `deployments list --json` is oldest-first. Sort by `created_on` descending; taking `[0]` verifies an old version and can pass while the real latest is wrong.
- `d1 migrations list` requires the database name/binding positional; a bare `--remote` errors with "Not enough non-option arguments".
- `secret list` returns names/types only; assert required names are present, never print values.

## Cron schedules

Wrangler has no list command for cron triggers. Read them from the API with the OAuth bearer:

```bash
TOK=$(python - <<'PY'
import tomllib
print(tomllib.load(open(r'C:/Users/germi/.wrangler/config/default.toml','rb'))['oauth_token'])
PY
)
curl -s --noproxy '*' -H "Authorization: Bearer $TOK" \
  "https://api.cloudflare.com/client/v4/accounts/<account>/workers/scripts/<worker>/schedules"
```

Compare `result.schedules[].cron` to `triggers.crons`.

## Build-context hygiene (.worktrees / .dockerignore / .wranglerignore)

Before any deploy, verify exclusions are present (not optional):
```bash
grep '.worktrees/' .dockerignore .wranglerignore || echo MISSING
grep 'node_modules/' .dockerignore .wranglerignore || echo MISSING
```

A desktop preview/worktree (`.worktrees/dynamic-focused-dashboard`, `desks/` mirrors with `node_modules/`) adds 500MB+ to the build context; the deploy then hangs at `Configuring firecracker`. If the deploy hangs >5min with no log output after `Pulling container image`, the context is almost certainly too large — kill the deploy process, fix exclusions, retry. Confirm with `.dockerignore` `-v` check: `cat .dockerignore | grep -vE '^#|^$' | wc -l` (should include exclusions).

## Deployed-state verification (not deploy-exit-only)

After deploying a central/passive worker or any modified bundle:
1. `curl -s .../workers/scripts/<script>/settings` → confirm `compatibility_date`, `bindings`, no `crons` trigger.
2. `curl -s .../workers/scripts/<script>/triggers` → confirm `cron` absent (if removing); compare `triggers.crons` to `wrangler.jsonc`.
3. Download deployed bundle (`GET .../scripts/<script>` returns multipart with `index.js`): `grep -ci 'ensureDeskLinks'` must be 0; `grep -ci 'central is passive'` must be 1 (for passive central fix). Never trust the deploy output; trust the bundle content.
4. Confirm stale sub-config removed (e.g. `central/fib-central-agent/wrangler.jsonc` deleted, only root/config-level `wrangler.jsonc` exists and matches deployed `compatibility_date`).
5. Confirm `.worktrees/` is NOT tracked in git (submodule pointer removed): `git ls-files .worktrees` should return nothing.

## Post-deploy probes

```bash
curl -sS -m 20 https://<worker>.<account>.workers.dev/_edge-health          # 200 JSON
curl -sS -m 20 -o /dev/null -w '%{http_code}\n' https://<worker>.<account>.workers.dev/internal/snapshot  # 401 unauthenticated
curl -sS -m 20 -o /dev/null -w '%{http_code}\n' https://<worker>.<account>.workers.dev/client            # 410 when browser stream is disabled
```

Use `--noproxy '*'` if a proxy env var is set; otherwise curl can report a local server down.

## Deploy scope

A whole-Worker deploy publishes the entire current tree, not just your files. Before deploying:

- `git status` clean for the desk; know what commit will ship.
- If a parallel owner has undeployed runtime commits, do not deploy for a docs/script-only change.
- Make binding/config/runtime changes, then deploy and record the new version ID.
- After deploy, re-run the live-state comparison and probes above.

## Desk parity preflight

Before a per-desk deploy, assert in the desk config:

- worker name matches `vars.DESK_ID` (e.g. `fib-alpaca-1-agent` / `alpaca-1`);
- `main` exists; every DO/Workflow `class_name` is exported by the source;
- migration tags are unique and append-only;
- D1 binding + `migrations_dir` exist; Vectorize index, Workflow name/class, and rate-limit namespace carry the desk's number;
- `triggers.crons` is non-empty.

A small wrapper script that runs these checks, then `npm run check`, then deploy + live verify is the repeatable form. Do not rely on a prose checklist.
