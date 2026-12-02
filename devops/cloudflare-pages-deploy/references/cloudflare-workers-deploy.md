# Cloudflare Workers Deployment — Pitfalls & Patterns

## When to Use This Reference

- Deploying TypeScript/Node.js APIs to Cloudflare Workers via wrangler
- Wrangler CLI errors on Windows MSYS/Git Bash
- Durable Objects binding validation failures
- node_modules resolution issues in monorepo/subdirectory projects
- Static asset serving from Workers (frontend + API combined)
- SPA-first routing on Workers (React/Vite frontend + Hono API)

## Wrangler v3 -> v4 CLI Changes

| v3 (old) | v4 (current) |
|----------|-------------|
| `--main src/index.ts` flag | **Removed** — use positional arg |
| `--no-bundle` + `--minify` | **Incompatible** — can't combine |

**Note:** v3 wrangler still works but shows "out of date" warning. It can deploy successfully.

## wrangler.toml vs wrangler.json

**Critical:** Wrangler v3 looks for `wrangler.json` (NOT `wrangler.toml`) for migration tags and some config. If the worker has server-side migration tags (e.g. `v4`), you MUST create a `wrangler.json` with the matching migration declaration.

**Dual config pattern for monorepo:** Root `wrangler.toml` defines the Worker entry point and assets; `api/wrangler.json` has the full config with migration tags and asset details. Deploy from the subdirectory:
```bash
cd api && npx wrangler deploy src/index.ts
```

## SPA-First Routing Pattern

When serving a React/Vite SPA from a Worker, the root path `/` must return the SPA's `index.html`, not a JSON API response.

**Use `not_found_handling = "single-page-application"` in the `[assets]` block:**

```json
{
  "assets": {
    "directory": "../frontend/dist",
    "binding": "ASSETS",
    "not_found_handling": "single-page-application",
    "run_worker_first": true
  }
}
```

- `run_worker_first: true` — Worker handles the request first, so API routes work before asset fallback
- `not_found_handling: "single-page-application"` — Unknown paths serve `index.html` instead of 404

**Hono routing for SPA-first:**

```typescript
const app = new Hono<{ Bindings: { ASSETS: any } }>();

// API routes first
app.route('/api/market', marketRoutes);
app.route('/api/analytics', analyticsRoutes);
app.route('/api/brokers', brokerRoutes);

// API status (NOT at root — root is the SPA)
app.get('/api/status', (c) => c.json({ name: 'Hermes Trading API', version: '0.1.0', status: 'operational' }));
app.get('/health', (c) => c.json({ status: 'ok', timestamp: Date.now() }));

// Clean 404 for API routes, SPA fallback for everything else
app.notFound((c) => {
  const path = new URL(c.req.url).pathname;
  if (path.startsWith('/api/')) {
    return c.json({ error: 'Not found', path }, 404);
  }
  return c.env.ASSETS.fetch(c.req.raw);
});
```

**Key:** Do NOT use `app.get('*')` as a catch-all — `app.notFound()` is cleaner and only fires for unmatched routes (the SPA fallback via `not_found_handling` handles the rest).

**Move root JSON endpoint to `/api/status`** — `/` is the SPA. Don't fight it.

## Durable Objects — Server-Side Binding Validation

Cloudflare validates DO bindings **server-side at deploy time**. If a Worker previously had DO bindings, wrangler rejects deployment unless the entrypoint exports matching class names — even if wrangler.toml no longer references them.

### Error Pattern: Progressive Class Discovery

Each deploy attempt reveals ONE missing class. The cycle is:

```
Deploy -> Error: "does not export class 'X'" -> Add export -> Deploy -> Next class...
```

**Known DO classes from hermes-trading project:**
- `HermesAgent` (binding name: `HERMES_AGENT`)
- `HermesAgentDO` (separate binding, same codebase)
- `MarketDataDO` (binding name: `MARKET_DATA_DO`)
- `QuantumNexusTeamAgent`
- `StockExecutorAgentDO`

**Fix pattern:**
```typescript
export class HermesAgent {
  fetch() { return new Response('HermesAgent DO - not implemented'); }
}
export { HermesAgent as HermesAgentDO };
export class QuantumNexusTeamAgent {
  fetch() { return new Response('QuantumNexusTeamAgent DO - not implemented'); }
}
export class StockExecutorAgentDO {
  fetch() { return new Response('StockExecutorAgentDO - not implemented'); }
}
export class MarketDataDO {
  fetch() { return new Response('MarketDataDO - not implemented'); }
}
```

**Alternative fixes:**
1. Recreate Worker with new name (no legacy bindings)
2. Remove bindings in Cloudflare Dashboard
3. Use `export { OriginalClass as RequiredName }` aliases to satisfy multiple binding names

### Migration Tag Must Match Exactly

Error: `Cannot apply new-sqlite-class migration to class 'X' that is already depended on by existing Durable Objects [code: 10074]`

Fix: Add `migrations` array to `wrangler.json`:
```json
{
  "migrations": [{ "tag": "v4", "new_sqlite_classes": ["MarketDataDO"] }]
}
```

### Renaming a DO Class Requires `renamed_classes`

When you need to BOTH rename a DO class AND switch to SQLite-backed (`new_sqlite_classes`), you CANNOT use `new_sqlite_classes` directly on the new name. You MUST use `renamed_classes` migration:

```toml
# WRONG — will fail with "already depended on by existing Durable Objects"
[[migrations]]
tag = "v6"
new_sqlite_classes = ["HermesMarketAgent"]

# CORRECT — rename first
[[migrations]]
tag = "v6"
renamed_classes = [
  { from = "MarketDataDO", to = "HermesMarketAgent" }
]
```

**Error pattern:**
1. Deploy with `new_classes` → creates non-SQLite DO (v4)
2. Try `new_sqlite_classes` with new name → error 10074 ("already depended on")
3. Try `new_sqlite_classes` with old name → error 10074 ("cannot apply to existing")
4. **Fix:** Use `renamed_classes` migration

**Note:** The old class MUST still be exported from the Worker, even if it's just a stub. Wrangler validates that all previously-deployed DO classes have matching exports.

## Windows MSYS / Git Bash Gotchas

- **Path doubling:** `--config /c/Users/...` may double. Always `cd` to project dir first, use relative paths.
- **npx resolution:** Ensure project-local node_modules/.bin/wrangler is used, not global.

## TypeScript "WebWorker" Lib Gotchas

When targeting `WebWorker` in tsconfig.json, older TypeScript versions don't include `Set`, `Map`, `Promise`, `Array.from`, `Array.find`, etc.

**This does NOT block `wrangler deploy`** — wrangler uses esbuild, not tsc. The errors only appear in the lint checker.

**Do NOT chase these lint errors.** Focus on actual deployment errors from the Cloudflare API.

**Pre-existing `node_modules/@types/*` errors** from pnpm workspace hoisting are also cosmetic. Exclude them in tsconfig:
```json
{ "exclude": ["node_modules", "dist", "../node_modules", "../frontend", "../shared"] }
```

## pnpm Workspace node_modules

Sub-packages in pnpm workspaces don't get their own node_modules. Fix: `cd api && npm install`

## Deployment Checklist

1. `cd` to project dir (with src/ and wrangler.toml/wrangler.json)
2. `npm install` deps locally if subdirectory
3. Build frontend: `cd frontend && npm run build`
4. Create `wrangler.json` with migration tags matching server-side state
5. Export ALL DO classes that have server-side bindings (add stubs if needed)
6. Move root JSON endpoint to `/api/status` — `/` is the SPA
7. Use `app.notFound()` for clean API 404s, not `app.get('*')`
8. `npx wrangler deploy src/index.ts`
9. If DO class error -> add export -> repeat until deploy succeeds
10. Verify API: `curl https://<worker>.<subdomain>.workers.dev/api/status`
11. Verify frontend: `curl https://<worker>.<subdomain>.workers.dev/` (should return HTML)

## Session Reference: 2026-05-30 hermes-trading full-stack deployment

- Converted Worker from API-only (JSON at `/`) to SPA-first (React at `/`, API at `/api/*`)
- Added `not_found_handling = "single-page-application"` + `run_worker_first = true`
- Created `wrangler.json` with migration tags to satisfy server-side DO bindings
- Exported 5 DO stub classes (progressive discovery: HermesAgent → MarketDataDO → HermesAgentDO → QuantumNexusTeamAgent → StockExecutorAgentDO)
- Final deploy: `cd api && npx wrangler deploy src/index.ts`
- Key insight: wrangler.json (not wrangler.toml) controls migration tags and asset config
- Key insight: `app.notFound()` + `not_found_handling` is cleaner than `app.get('*')` for SPA fallback
