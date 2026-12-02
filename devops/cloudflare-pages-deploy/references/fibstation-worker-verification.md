# FibStation Cloudflare worker verification (fibstation-equities)

Canonical repo: `C:\Users\germi\Desktop\fibstation-equities` (GitHub
`gjl305-sketch/fibstation-equities`). Donor/live tree (has .env + live state):
`~/Desktop/trading-system-overhaul-2026-07-23`. The canonical repo carries NO
live packets — probe live behavior against the donor server (port 5000).

## Verification battery after any worker/central/shared-core change

```bash
# typecheck: central + each desk (desks pull @fib/worker-core transitively)
cd central/fib-central-agent && npm run typecheck
cd desks/alpaca-1/cloudflare && npm run typecheck   # repeat alpaca-2, alpaca-3

# worker-core pure suites — esbuild bundle then node; bundles must go to
# $LOCALAPPDATA/Temp, NOT /tmp (native esbuild/node do not resolve MSYS /tmp)
./desks/alpaca-1/cloudflare/node_modules/.bin/esbuild \
  packages/worker-core/test/<suite>.test.ts --bundle --format=esm --platform=node \
  --outfile=$LOCALAPPDATA/Temp/<suite>.test.mjs && node $LOCALAPPDATA/Temp/<suite>.test.mjs
# suites: connection state tool-policy scheduling skills-memory jobs-fibers
#         transport packet link-state intelligence routes

# repo guards
node scripts/tests/test_central_guard.cjs
node scripts/tests/test_takeover_guards.cjs
node scripts/tests/test_worker_portfolio_protection.cjs
node scripts/tests/test_worker_scheduled_entrypoint.cjs
git diff --check
```

## Desk invariants to re-verify before closing

- `grep -c d1_databases desks/alpaca-*/cloudflare/wrangler.jsonc` → 0 (D1 was
  removed from the data-log path; do not restore — packets/journals are local).
- Desk crons exactly `* 13-20 * * 1-5`; central cron `*/5 * * * *`.
- PAPER endpoints only (`paper-api.alpaca.markets`); never print BRIDGE_TOKEN
  or broker keys. New shared-core modules must stay pure (no bindings/I/O) so
  desks compile them unchanged.

## Deploy + record

```bash
bash scripts/deploy.sh --central "message"
# --desks deploys all three; do NOT redeploy desks when only central/shared
# core changed — typecheck is enough. deploy.sh env-scrubs
# CLOUDFLARE_API_TOKEN/CF_API_TOKEN before wrangler (OAuth session used).
```

Deploy prints `Current Version ID: <uuid>` — record it verbatim in the
engineering report; `wrangler deployments/versions list` can lag behind.

## Live verification boundaries

- `fib-central-agent.gjl305.workers.dev` sits behind Cloudflare Access → public
  curls 302 to login and authed `/internal/*` probes fail externally. Verify
  central behavior through the DESKS: `https://fib-alpaca-1-agent.gjl305.workers.dev/status`
  (desks have allow-all Access apps) shows `connections.local-server` and —
  after central wakes — `connections.overseer`.
- After a central deploy the outbound desk WS links re-form on the next central
  cron wake (up to ~5 min); a fresh deploy legitimately shows local-server only.
- Local server liveness: `curl http://127.0.0.1:5000/api/health` → process,
  project_root, and `worker_ingress` connected count (3/3 = desks attached).

## Scout ingestion slice verification (scout/equity-scan)

Once Access gates the central hostname, external curls to `/ingest` and
`/internal/overview` 302/403 — but an intra-account collector Worker still
reaches them: `services: [{ binding: "CENTRAL", service: "fib-central-agent" }]`
in the collector's wrangler.jsonc, then `env.CENTRAL.fetch(url, headers: {
"x-fib-bridge-token": secret })`. This is the documented route to verify the
live path:

```bash
# collector deploy (env-scrub like deploy.sh; OAuth session)
cd scout/equity-scan && npm run typecheck && \
  env -u CLOUDFLARE_API_TOKEN -u CF_API_TOKEN node_modules/.bin/wrangler deploy
env -u CLOUDFLARE_API_TOKEN -u CF_API_TOKEN node_modules/.bin/wrangler secret put BRIDGE_TOKEN
# feed the token from the donor .env mirror (CF_ALPACA1_WORKER_TOKEN) via stdin,
# never echo it; then confirm cron pushes with:
env -u CLOUDFLARE_API_TOKEN -u CF_API_TOKEN \
  node_modules/.bin/wrangler tail --format pretty scout-equity-scan
# expect per-minute lines: event:cron_push, status 200, accepted:true,
# body shows packet_count incrementing (the DO-side evidence)
```

`wrangler dev` locally does NOT load real secrets — the manual `GET /collect`
route will report `bridge_token_unconfigured` even though `/ingest` works when
deployed. Judge the deployed cron via `wrangler tail`, not the dev instance.

**Shared-secret drift triage (BRIDGE_TOKEN 401 with a known-good token):**
distinguish WHICH side drifted without reading any secret — probe the desk with
the same mirror token; a desk `/internal/*` returning 404 (not 401) means auth
passed there, so the drifted side is central. Re-pin central's secret with
`wrangler secret put BRIDGE_TOKEN` (no code redeploy); desk `/status`
`connections.overseer` returning (private_clients 2) and collector
`accepted:true` confirm. Do not rotate all workers at once — the live donor
server's account WS/bridge depends on the mirror value in its .env.

## Data-plane/intelligence contracts (shared core)

Prepared v2 packet (`schemaVersion=2`, from server preflight packets) and the
normalized v1 doc (`normalizePacket` projection) are both accepted by central
`/ingest`; the five link states and the Hermes-first/resident-fallback
intelligence boundary live in `packages/worker-core/src/{packet,link-state,intelligence,snapshot}.ts`.
Change those ONCE in shared core — never per-desk copies. Market snapshot
windows (premarket/open/midday/eod ET) are in `snapshot.ts`.
