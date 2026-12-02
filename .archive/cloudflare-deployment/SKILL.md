---
name: cloudflare-deployment
description: "Deploy CF Workers on Windows: DOs, wrangler, tokens."
version: 1.1.0
author: Hermes Agent
license: MIT
category: devops
---

# Cloudflare Workers Deployment — Windows Patterns

Deploy Cloudflare Workers with Durable Objects, handle wrangler limitations on Windows, and troubleshoot token scoping issues.

## Prerequisites

### Required Token Scopes

**WRONG:** A token that passes basic auth (lists scripts, reads account) but fails on Services API is missing scope. Common errors:

| Error Code | Message | What Failed | What to Add |
|------------|---------|-------------|-------------|
| 10405 | "Method not allowed for this authentication scheme" | Services Write | Workers Scripts/Edit, Workers Services Edit |
| 10000 | "Authentication error" | Expired/revoked | Regenerate token |
| 9106 | "Authentication failed (status: 400)" | Wrong format | Use `Authorization: Bearer <token>` |

**Always test first before deploying:**
```bash
curl -s https://api.cloudflare.com/client/v4/accounts/$CF_ACCT/workers/scripts \
  -H "Authorization: Bearer $CF_TOKEN" | python3 -m json.tool
```

### Wrangler Versions

**wrangler 3.x** — Stable, but `migrate*` commands crash on Windows.

**wrangler 4.x** — Works for `deploy`, `deploy --dry-run`, `versions`, `d1`, `secret`, `workflows`, and DO bindings on Windows (verified with desk-local 4.128). The old `wrangler migrate deploy/list` libuv crash is real, but a normal deploy applies DO migrations from `wrangler.jsonc` directly — you do not need the `migrate` commands for a standard deploy.

**Recommendation:** Use the **desk-local pinned wrangler** (`npm run` scripts or `node_modules/.bin`). Do not preemptively downgrade to 3.x; global-vs-local version drift is the more common confusion.

## Deployment on Windows

### The Durable Object Problem

`wrangler migrate deploy` and `wrangler migrate list` **crash on Windows MSYS bash** with:
`Assertion failed: !(handle->flags & UV_HANDLE_CLOSING), file src\win\async.c, line 76`

**Workaround: deploy first, migrate second** — note that a normal `wrangler deploy` already applies `migrations[]` from `wrangler.jsonc`; the `wrangler migrate` commands are only needed for manual/out-of-band migration work. If the migrate command itself crashes, use the dashboard/API path below.
1. `npx wrangler deploy` — uploads code successfully
2. If DO migration fails, fix via CF Dashboard → Workers → Services → [Worker] → Durable Objects → create migration
3. Or use direct API (requires Services Write scope)

### Deploy Checklist

```bash
# 1. Install deps (often missing dist/)
npm install --save-dev

# 2. Build if needed (static assets)
npm run build  # or vite build

# 3. Run first — should work even if DO migr
npx wrangler deploy

# 4. Wait — if DO migration crashes, fix separately. Do NOT try to redeploy yet.
# Use dashboard or API to apply migration for DO class
```

### When Deploy Fails: Diagnose Order

1. **Script doesn't exist**: Token missing Workers Scripts Edit → create new token with Scripts Edit
2. **Script exists but migration fails**: Token missing Services Edit → upgrade token or fix via dashboard
3. **Durable Object class not found**: Migration hasn't been applied. Use dashboard or re-deploy after migration
4. **AI binding fails**: Add `"ai": { "binding": "AI" }` to wrangler.jsonc AND `AI: Ai` to env type

### Example: Fresh Worker with DO

```jsonc
// wrangler.jsonc
{
  "name": "my-new-worker",
  "main": "src/server.ts",
  "account_id": "your-account-id",
  "compatibility_date": "2024-12-01",
  "compatibility_flags": ["nodejs_compat"],
  "durable_objects": {
    "bindings": [{ "name": "MY_DO", "class_name": "MyDoClass" }],
    "migrations": [{ "tag": "v1", "new_sqlite_classes": ["MyDoClass"] }]
  }
}
```

## Wrangler Auth Sources (Windows)

Wrangler reads credentials from ONE source at a time, in precedence order. If `wrangler whoami` fails, the active source may be stale even though another source is valid:

- **`CLOUDFLARE_API_TOKEN` env var** (`cfat_…` prefix) — highest precedence. A stale/rotated token here shadows everything else and produces `Invalid access token [code: 9109]`.
- **OAuth token** in `~/.wrangler/config/default.toml` (`oauth_token = "cfoat_…"`, full scopes incl. `workers:write`, `d1:write`, `workers_kv:write`) — works independently of the env var.
- **Any other API token passed via env** — e.g. `MCP_CLOUDFLARE_API_KEY` also authenticates wrangler.

**Recovery when `whoami` fails:** first check monotonic evidence, then the token age — the same 9109/join fail has two different cures:
- If `$CLOUDFLARE_API_TOKEN` is present but stale: force the OAuth path by unsetting the env var (never kill/reconfigure anything):
```bash
env -u CLOUDFLARE_API_TOKEN npx wrangler whoami   # confirm account shows up
env -u CLOUDFLARE_API_TOKEN npx wrangler deploy   # then deploy with the same
```
- If `env -u` STILL returns 9109/Invalid access token: the OAuth token in `~/.wrangler/config/default.toml` has EXPIRED (check `expiration_time = <UTC>`). The npx/wrangler .cmd shim silently re-injects the inherited `CLOUDFLARE_API_TOKEN` even after `env -u` (watch: `env -u CLOUDFLARE_API_TOKEN node -e "console.log(!!process.env.CLOUDFLARE_API_TOKEN)"` says `false`, but wrangler still reads the env var), so the clean path is to refresh `default.toml` directly — it carries a `refresh_token` that is still valid and grants the full scope set:
```bash
REF=$(python -c "import re;print(re.search(r'refresh_token\s*=\s*\"([^\"]+)\"',open(r'C:/Users/germi/.wrangler/config/default.toml').read()).group(1))")
curl -s -X POST "https://dash.cloudflare.com/oauth2/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "grant_type=refresh_token" --data-urlencode "refresh_token=$REF" \
  --data-urlencode "client_id=54d11594-84e4-41aa-b438-e81b8fa78ee7"
# returns {access_token, expires_in, refresh_token, scope} — wrangler's stored OAuth auto-refreshes on next use
```
Refresh tokens are single-use: after the curl consumes it, `default.toml` still holds the OLD refresh token until wrangler rewrites it, so a second direct refresh 403s — the valid path afterwards is `npx wrangler whoami` (wrangler refreshes the file itself), not another curl.
Check the OAuth token's scopes in `default.toml` first — if they include `d1:write` and `workers_kv:write`, the OAuth path can create D1 DBs, bind KV, and deploy without any token rotation.

## Verifying Deployed Secrets (read-only audit)

Worker broker/auth credentials live in the **CF dashboard secrets + `wrangler.jsonc` vars — NOT the local repo `.env`** (user rule; local `.env` holds local-script keys only). To audit what a deployed Worker actually has:

**Run Wrangler from the Worker directory** so it picks up `wrangler.jsonc`. `wrangler` and `npx wrangler` both work from MSYS bash when the desk-local install is present; if `npx wrangler` cannot resolve the binary, fall back to the npm shim or the desk-local binary:
```bash
WR="C:/Users/germi/AppData/Roaming/npm/wrangler.cmd"          # npm shim
env -u CLOUDFLARE_API_TOKEN "$WR" secret list --name fib-alpaca-1-agent   # JSON: names + type only
# or: ./node_modules/.bin/wrangler secret list
```

**Live desk-worker secrets profile (all 3 desks verified 8/8, 2026-08-31):**
- `ALPACA_API_KEY`, `ALPACA_API_SECRET` (per-desk paper creds)
- `BRIDGE_TOKEN` (private WS ingress auth)
- `CF_ACCESS_CLIENT_ID`, `CF_ACCESS_CLIENT_SECRET` (Access service token)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS`, `TELEGRAM_HOME_CHANNEL` (broadcast)

**Read `wrangler.jsonc` `vars` for the flip-able knobs** (`DRY_RUN`, `TRADING_ENABLED`, `TRADING_MODE`, `ENVIRONMENT`) and cross-check against `/status` — a live Worker reporting `dry_run:false`/`trading_enabled:true` means paper execution is ARMED (orders will submit once gates pass). Audit liveness via `/status`:
```bash
curl -s -H 'User-Agent: fib-audit' https://fib-alpaca-N-agent.gjl305.workers.dev/status
# -> desk_id, environment, dry_run, trading_enabled, upstream[], private/public_clients, checkpoint
```

## Deploy Verification & Generated Types

Run these before and after every desk deploy; full command matrix and JSON shapes in `references/deploy-verification.md`.

- **Verify live state, not just the deploy exit code.** `npx wrangler versions view <version-id> --json` exposes `resources.bindings`, `resources.script_runtime.migration_tag`, and `resources.script.named_handlers`; compare them to `wrangler.jsonc`. A deploy that exits 0 can still leave a binding, var, or DO tag wrong.
- **`wrangler deployments list --json` is oldest-first.** Sort by `created_on` descending before taking the latest version; `deployments[0]` verifies an old deployment and passes while the real latest is broken.
- **`wrangler d1 migrations list` needs the database positional** — `wrangler d1 migrations list <db> --remote`. A bare `--remote` exits with "Not enough non-option arguments".
- **Run `npx wrangler types --check` after any `wrangler.jsonc` var/binding change** and commit the regenerated `worker-configuration.d.ts` in the same change. Generated types silently lag the config while `tsc` still passes against a hand-written `Env`; only `--check` catches the drift.
- **Wrangler has no cron-list command.** Read schedules from the API: `GET /accounts/<acct>/workers/scripts/<script>/schedules` with the OAuth bearer from `~/.wrangler/config/default.toml`, then compare to `triggers.crons`.
- **Read the DEPLOYED bundle to learn which branch is live, not just `wrangler.jsonc`.** `.../workers/scripts/<script>/content` returns an empty body; `.../workers/scripts/<script>/content/v2` returns the bundle (multipart) — save it and `grep` the guard strings and log-event names (`SERVER_PACKET_PUSH !== "false")`, `scheduled_gate_closed`, `cascade-arm`, `alarm_fire`) to see what the live scheduler really does. A var missing from `vars` is not a missing code path: an unset var makes `if (env.X !== "false") return;` TRUE and silently disables the path, while the repo source and README still describe the enabled behavior. Cron schedules are UTC — a `13-20` window is 09:00–16:00 ET under EDT and 08:00–15:00 ET under EST.
- **Probe the deployed Worker, not just the config:** `/_edge-health` should return 200, `/internal/*` should return 401 without the bridge token, and a disabled `/client` route should return 410.
- **A whole-Worker deploy publishes the entire current tree.** If a parallel owner has undeployed runtime commits, do not run `wrangler deploy` for a docs/script-only change — script and doc edits need no deploy; only binding/config/runtime changes do.
- **Per-desk preflight before deploy:** worker name matches `DESK_ID`, `main` exists, every DO/Workflow class is exported, migration tags are unique and append-only, D1 database + `migrations_dir` exist, Vectorize/Workflow/rate-limit values match the desk. A tiny desk-local wrapper that runs this plus `tsc` + `wrangler deploy --dry-run` beats a prose checklist.

## Model Switching (No Redeploy Needed)

If you change which CF AI model a Worker uses (e.g. `minimax/m3` → `@cf/zai-org/glm-4.7-flash`), you do **not** need to redeploy. Model execution is server-side. Just change the model string in code and restart or wait for next invocation.

**Only redeploy if:**
- Changes to bindings (AI, DO, D1, KV)
- New entry points
- TypeScript/JavaScript file changes

## Free Tier Limits

| Limit | Value |
|-------|-------|
| Requests/day | 100,000 per day |
| CPU time/request | 10 ms |
| Memory | 128 MB |
| DO instances | Unlimited |
| Workers per account | 100 |
| KV writes/day | 1,000 |
| KV reads/day | 100,000 |
| D1 databases (free) | 10 per account — creating an 11th fails even on a paid-adjacent account |
| KV namespaces | Free plan includes KV; reusing ONE existing namespace with prefixed keys (`desk:acct1:…`, `desk:acct2:…`) avoids the cap and keeps keys queryable |

**Prefer REUSING existing D1/KV rather than creating new ones** (free-plan caps + user preference for no added resources). Check what exists first:
```bash
env -u CLOUDFLARE_API_TOKEN npx wrangler d1 list
env -u CLOUDFLARE_API_TOKEN npx wrangler kv namespace list
```

### Pitfalls (CF Workers general)

- **Cannot convert existing non-sqlite DO to sqlite** — must rename to new class name
- **Migration tag must be unique per Worker** — cannot reuse tag across deployments
- **Asset too large from `node_modules`** — `wrangler deploy` scans repo root; `node_modules/workerd/bin/workerd` (127 MiB) exceeds 25 MiB asset cap. Add `.wranglerignore` (`node_modules/`, `.git/`, `.worktrees/`, `dist/`) in every cloudflare dir; never rely on package.json references alone. Do NOT add `assets: { directory: "." }`.
- **Durable Objects require `--compatibility_date` after 2022-01-01** — use 2024-12-01 min
- **Durable Object classes must be exported** — `export class MyDoClass extends DurableObject {}`
- **Wrangler v4.x DO export warnings** — they surface missing/renamed DO classes or an unexported class. Fix the config/source; do not downgrade — wrangler 4.x deploys DO bindings correctly on Windows.
- **D1 multi-statement `--file` can fail with `no such column: ts` / `SQLITE_ERROR`** — D1 `execute --file` and multi-statement `--command` run statements in one batch; a later `CREATE INDEX … ON t(col)` can fail when the table/column was created earlier in the SAME batch (or when a pre-existing table with a different schema silently wins the `IF NOT EXISTS`). **Run each DDL statement as its OWN `wrangler d1 execute --command`** (sequential single statements), and before migrating a shared DB check the actual schema: `PRAGMA table_info(t)` / `SELECT name FROM sqlite_master WHERE type='table'`. If a stale prior-session table lacks a column, `DROP TABLE` it first (after confirming it's empty) then recreate.
- **Stale deployed Worker = 404 on new routes** — a server polling a Worker route (`/internal/snapshot`, etc.) returning `HTTP 404 not_found` usually means the DEPLOYED bundle predates that route (source has it, deployment doesn't). Verify by curling the Worker's `/status` (shows checkpoint/reason), then just `wrangler deploy` the current source — no server-side change needed. Check aged routes in server logs: `worker_ingress[acctN] parked after N failures`.
- **`wrangler kv key list` may print `[]` even when keys exist** — verify KV writes via the direct API instead:
```bash
TOK=$(grep -oE 'oauth_token = "[^"]+"' ~/.wrangler/config/default.toml | cut -d'"' -f2)
curl -s https://api.cloudflare.com/client/v4/accounts/$ACCT/storage/kv/namespaces/$NS/keys?limit=10 \
  -H "Authorization: Bearer ***"
```
- **Adding D1/KV bindings to an existing Worker requires `wrangler deploy`** (bindings change forces redeploy) — vars alone (`ENVIRONMENT=live`, `DRY_RUN=false`) also need deploy. Verify post-deploy with `/status` showing `db/kv/telegram: true` and `entry_permitted`.

## Related Skills

- `cloudflare-workers` — Core Workers development (bindings, D1, KV, Hono)
- See `references/wrangler-windows-issues.md` for session-specific token scope errors and crash patterns
- See `references/deployment-triage.md` for the multi-platform audit checklist (fly.toml contradictions, minimal clarification, verification order, concrete fixes for memory conflict / wrangler.toml backup / vercel.json / git email mismatch).
- See `references/fib-desk-worker-d1-kv.md` for the full desk-worker D1/KV integration recipe (schema, bindings, crypto stop arming, live checks, pitfalls)
- See `references/fib-desk-worker-execution-protection.md` for the execution/heartbeat/protection layer added 2026-08-31 (intent endpoint, throttled heartbeat, protection verification, dust + feed/trade-symbol bug fixes)
- `scripts/deployment-triage-check.py` — runnable self-check for triage rules.

### Desk Worker Pitfalls

- **Per-desk cascade offset mismatch** — `CASCADE_OFFSET_MS` must be unique per desk (a1=0, a2=20000, a3=40000). If two desks share the same offset they fire in parallel → broker order conflicts. Verify via `/status` that each desk reports a distinct phase.
- **`CASCADE_STAGGER_MS` must match the actual stagger in code** — if you change the env var but the worker code hardcodes a different stagger, alarms drift off the phase grid and desks can collide. Verify the env var matches the source.

## Desk Worker Execution, Heartbeat & Protection (2026-08-31)

Production layer added on top of the D1/KV wiring. The full recipe lives in `references/fib-desk-worker-execution-protection.md`. Key applied patterns:

1. **Authenticated HTTP execution endpoint** — `POST /internal/intent` (same `x-desk-bridge-token` auth as `/internal/snapshot`) accepts `execution.protected_order.intent` over plain HTTP. Nobody needs a persistent WS (`private_clients=0`) to fire orders; a local strategy layer can curl the Worker. WS `/bridge` and HTTP `/internal/intent` share one `dispatchProtectedIntent()` so execution gates are identical in both paths.
2. **Throttled station heartbeat** — `broadcastStationUpdate()` compares the checkpoint to the previous cycle, logs every change to D1 `desk_events`, broadcasts `station.cycle` to the bridge, and pings Telegram at most once per 120s. Change-detected via `JSON.stringify(prev.checkpoint) !== JSON.stringify(checkpoint)`.
3. **Automatic broker-stop verification** — every `runCycle()` calls `verifyProtection(snapshot)`: any open position without a resting stop/bracket leg (`stop*` type or `order_class` bracket/oto/otoco, excluding canceled/expired/replaced/filled) is logged to `desk_events`, broadcast as `station.recovery_required`, and Telegram-alerted. The desk never silently carries unprotected risk.
4. **Two protection-verification bugs to avoid** (both hit and fixed 2026-08-31):
   - **Feed vs trade symbol forms**: Alpaca reports crypto ORDER symbols in feed form (`SOL/USD`) while POSITIONS use trade form (`SOLUSD`). Compare them raw and every valid stop "misses" its position → `protection_missing` every cycle. Normalize with `toTradeSymbol(order.symbol)` before building the protective set.
   - **Dust residues**: paper accounts carry nanounit leftovers (`qty 0.000000001`, `market_value 0`). Filter `qty < 1e-6 && market_value < 1` BEFORE the unprotected check or you get alert spam every cycle. On paper desks this is expected, not a real risk flag.
5. **Five-path landing mandate (user rule)**: desk updates must land in ALL of (a) UI dashboard, (b) Telegram, (c) agent-local (server ingress / overseer), (d) local log DBs (D1), (e) UI cache (KV + local mirror). Any one path missing is a defect — verify each explicitly after wiring.

## Pitfalls

- **Cannot convert existing non-sqlite DO to sqlite** — must rename to new class name
- **Migration tag must be unique per Worker** — cannot reuse tag across deployments
- **Asset too large from `node_modules`** — `wrangler deploy` scans repo root; `node_modules/workerd/bin/workerd` (127 MiB) exceeds 25 MiB asset cap. Add `.wranglerignore` (`node_modules/`, `.git/`, `.worktrees/`, `dist/`) in every cloudflare dir; never rely on package.json references alone. Do NOT add `assets: { directory: "." }`.
- **Durable Objects require `--compatibility_date` after 2022-01-01** — use 2024-12-01 min
- **Durable Object classes must be exported** — `export class MyDoClass extends DurableObject {}`
- **Wrangler v4.x DO export warnings** — they surface missing/renamed DO classes or an unexported class. Fix the config/source; do not downgrade — wrangler 4.x deploys DO bindings correctly on Windows.
- **D1 multi-statement `--file` can fail with `no such column: ts` / `SQLITE_ERROR`** — D1 `execute --file` and multi-statement `--command` run statements in one batch; a later `CREATE INDEX … ON t(col)` can fail when the table/column was created earlier in the SAME batch (or when a pre-existing table with a different schema silently wins the `IF NOT EXISTS`). **Run each DDL statement as its OWN `wrangler d1 execute --command`** (sequential single statements), and before migrating a shared DB check the actual schema: `PRAGMA table_info(t)` / `SELECT name FROM sqlite_master WHERE type='table'`. If a stale prior-session table lacks a column, `DROP TABLE` it first (after confirming it's empty) then recreate.
- **Stale deployed Worker = 404 on new routes** — a server polling a Worker route (`/internal/snapshot`, etc.) returning `HTTP 404 not_found` usually means the DEPLOYED bundle predates that route (source has it, deployment doesn't). Verify by curling the Worker's `/status` (shows checkpoint/reason), then just `wrangler deploy` the current source — no server-side change needed. Check aged routes in server logs: `worker_ingress[acctN] parked after N failures`.
- **`wrangler kv key list` may print `[]` even when keys exist** — verify KV writes via the direct API instead:
```bash
TOK=$(grep -oE 'oauth_token = "[^"]+"' ~/.wrangler/config/default.toml | cut -d'"' -f2)
curl -s https://api.cloudflare.com/client/v4/accounts/$ACCT/storage/kv/namespaces/$NS/keys?limit=10 \
  -H "Authorization: Bearer $TOK"
```
- **Adding D1/KV bindings to an existing Worker requires `wrangler deploy`** (bindings change forces redeploy) — vars alone (`ENVIRONMENT=live`, `DRY_RUN=false`) also need deploy. Verify post-deploy with `/status` showing `db/kv/telegram: true` and `entry_permitted`.
- **Per-desk D1 isolation (user rule: every file must be unique for every worker and its account)** — each desk Worker owns its own D1 database and its OWN `cloudflare/migrations/` directory. Archive shared migration dirs; never run one desk's migration SQL against another desk's DB. A worker bound to a legacy shared DB (e.g. alpaca-3 on `trade_db`) is a contamination hazard: after freeing quota, `wrangler d1 create <proper-name>`, rebind `database_name`/`database_id` in that desk's wrangler.jsonc, then migrate. Verify per-desk isolation: `SELECT name FROM sqlite_master WHERE type='table'` on each DB must not contain another desk's tables.
- **D1 free-tier cap is 10 databases** — creating an 11th fails with "maximum number of D1 databases". Before creating, check `wrangler d1 list`; repurpose an existing dedicated DB or free quota before adding a desk.
- **`d1 migrations apply --remote` reads LOCAL applied-state and can fail with code 7403** ("account not authorized") when the remote DB's table state doesn't match the local migration record — e.g. remote tables exist but local bookkeeping says they don't, or 001 was applied through a different source. When `migrations apply` errors, use the authoritative path: `wrangler d1 execute <db> --remote --file <sql>` for each migration file (both 001 and 002 create-all). Verify with `SELECT name FROM sqlite_master WHERE type='table'`.
- **Alpaca screener is the compute-saver for scans** — `data.alpaca.markets/v1beta1/screener/stocks/movers?top=10` (and most-actives) beat running TradingView for the desk cycle; keep Yahoo/TradingView as bounded fallbacks only.
- **Deploying an identical source to three sibling desks** — keep ONE `deskId`/class-name template and regenerate the N copies with a tiny Python replace (byte-parity), never hand-edit each spine. Re-verify the replacement string after generation (`const deskId = "alpaca-N";` and class name both present). When a desk track diverges (extra streaming code), apply the same targeted edits per file instead of copying one whole-track file into another.
- **Sequential sibling-desk deploys trip rate limit 10429** — firing N `wrangler deploy` back-to-back fails API calls after auth already passed. Space deploys (sleep ~20s between desks) and retry after cooldown; a 10429 is throttling, not broken credentials — don't rotate tokens for it. Distinguish from 9109 (stale env token shadowing OAuth, fixed by the `env -u` recovery above).
- **Ponytail/verification discipline (always-on):** Never build speculative abstractions (no interface with one implementation, no factory for one value). Every deploy must leave ONE verifiable check: `curl` of the deployed endpoint (health/status/triggers), a `git status` confirming `.worktrees/` excluded, and a `grep` verifying no stale `scheduled()`/`ensureDeskLinks()` remains in the deployed bundle. Never claim success from a deploy exit code alone; verify against the real deployed worker (`/settings`, `/triggers`, `/status`). If verification fails, diagnose root cause (bundle age, auth, `.worktrees` bloat, stale config file) rather than retrying blindly.
- **Cascade scheduling + the 11-step cycle** — see `references/desk-cascade-scheduling.md` for the DO-alarm stagger recipe (cron cannot express 40s offsets), the 11-step cascade, exit protocol, technical snapshot, and per-desk D1 tables.
- **Desk cycle trigger + packet contract** — see `references/desk-packet-pipeline.md` for who builds/triggers a cycle, the packet schema v2 accept gate, the four transport legs and which one is load-bearing, and the "no desk cycles at all" diagnosis ladder.
- **Observability traces are cheap and easy** — `observability: { enabled: true, traces: { enabled: true, head_sampling_rate: 0.05 } }` in wrangler.jsonc gives 5% request traces (enough to debug per-minute cycles without exhausting the budget); `head_sampling_rate` exists on the traces block, and a plain `traces { enabled: true }` is already default-on for many vendored configs.
- **A deployed Worker can be invisible behind a Cloudflare Access app** — `wrangler deploy` exits 0, `/health` still returns 302 to `gjl305.cloudflareaccess.com` with `Www-Authenticate: Cloudflare-Access`, while sibling Workers on the same account answer 200. Cause: the account has a catch-all "All Workers" Access app; each existing hostname has its own per-host app with a `non_identity` allow-all policy, and the NEW hostname has none yet, so the catch-all gates it. Fix = create the same per-host Access app (`type: self_hosted` + a `decision: non_identity` allow-all policy mirroring the siblings). The API call needs `Account › Cloudflare Access › Edit` scope; a Workers/R2 API token that lists scripts and reads Access apps will NOT create them (`auth.forbidden 1010`), so either script it with an Access:Edit token or ask the user to click the app in. Check siblings' working config first: `GET /accounts/<acct>/access/apps` then `.../policies` on a sibling's app id — replicate `domain`, `session_duration`, and the final `non_identity` policy exactly. Diagnose with the 302/`Www-Authenticate` header, not the deploy exit code.
- **Durable Object "overview" routes on a gated Worker need a cron to wake the DO** — a DO instance only spins up on an inbound request; if the public URL is behind Access, nothing ever reaches it and its outbound links never form. Add a `triggers.crons` entry whose scheduled handler `stub.fetch()`es the DO: `async scheduled(_c, env) { await env.DO.get(env.DO.idFromName("global")).fetch(new Request("https://internal/health")); }`. Verify the DO's work happened on the TARGET side (the desk `/status` connections show the new role) rather than trusting the tail log channel, which is often delayed/empty.
