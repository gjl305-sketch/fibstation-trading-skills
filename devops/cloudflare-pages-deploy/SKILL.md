---
name: cloudflare-fullstack
description: Complete Cloudflare full-stack development and deployment — Pages (Vite+TypeScript/React frontends) and Workers (Hono APIs, Durable Objects, D1, KV, Workers AI, WebSocket proxying). Covers build pipeline, type resolution, monorepo workspaces, DO migrations, D1/KV patterns, AI streaming, SPA-first routing, dedicated resource strategy, Windows MSYS pitfalls, and deployment verification.
version: 2.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [cloudflare, pages, workers, vite, typescript, deployment, build, frontend, monorepo, wrangler, api, hono, durable-objects, d1, kv, websocket, ai, websocket-proxy]
---

# Cloudflare Full-Stack Development & Deployment

## When to Use

- Cloudflare Pages build fails with TypeScript errors (`tsc && vite build`)
- Frontend can't resolve workspace packages (monorepo `@org/package` imports)
- Vite build errors in Cloudflare's build environment that don't reproduce locally
- Missing build scripts or incorrect `package.json` workspace configuration
- Type errors that only appear in Cloudflare's CI (different TS settings than local)
- **Cloudflare Workers deployment** — deploying TypeScript APIs via `wrangler` (see `references/cloudflare-workers-deploy.md` for DO binding pitfalls, wrangler v3→v4 changes, and Windows MSYS issues)

## Cloudflare Build Pipeline

Cloudflare Pages runs: `npm ci` → `npm run build` (per workspace if using `-ws`).
For each workspace it runs the `build` script. If any workspace fails, the whole deploy fails.

**Key difference from local builds:**
- Uses Cloudflare's own `tsc` invocation via the workspace's `build` script, NOT your local root-level `typecheck`
- `isolatedModules: true` in tsconfig is required for Vite compatibility
- `noEmit: true` in frontend tsconfig means Vite handles the emit, not tsc directly
- Cloudflare's `tsc` may use different lib targeting than your local setup
- The root-level `npm run typecheck` script may fail with errors (e.g. `Set`, `find` not found) that DO NOT affect the actual Cloudflare build — always test with `npm run build --workspace=<pkg>` instead

## Common Fixes

### 1. Workspace Package Resolution

**Symptom:** `Cannot find module '@hermes/shared' or its corresponding type declarations`

**Fix — two layers needed:**

**a) TypeScript path mapping** (`frontend/tsconfig.json`):
```json
{
  "compilerOptions": {
    "baseUrl": ".",
    "paths": {
      "@/*": ["./src/*"],
      "@hermes/shared": ["../shared/src/index"]
    }
  }
}
```

**b) Vite resolve alias** (`frontend/vite.config.ts`):
```ts
resolve: {
  alias: {
    '@': path.resolve(__dirname, './src'),
    '@hermes/shared': path.resolve(__dirname, '../shared/src/index'),
  },
}
```

Both are required — TypeScript needs the path for type checking, Vite needs the alias for bundling.

### 2. Directory-Based Type Barrels

**Symptom:** `Cannot find module` for types exported from a `types/` directory

**Cause:** `export * from './types'` works for files, but NOT for directories containing an `index.ts`.

**Fix:**
```ts
// Before (broken):
export * from './types';
// After (working):
export * from './types/index';
```

### 3. Missing Build Scripts on Workspace Packages

**Symptom:** `npm error workspace @hermes/api@0.1.0 — Missing script: "build"`

Every workspace listed in `workspaces` must have a `build` script. For API packages:
```json
{
  "scripts": {
    "build": "echo 'No build step for API package'"
  }
}
```

### 4. ImportMeta.env Type Errors

**Symptom:** `Property 'env' does not exist on type 'ImportMeta'`

Create `frontend/src/vite-env.d.ts`:
```ts
/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_API_URL: string;
  readonly VITE_WS_URL: string;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
```

### 5. Interface Index Signature Mismatch

**Symptom:** `Index signature for type 'string' is missing in type 'X'`

Add index signature to shared interfaces that need flexible property access:
```ts
export interface PriceData {
  symbol: string;
  price: number;
  [key: string]: unknown;
}
```

### 6. Named vs Default Export Mismatch

**Symptom:** `Module '"./Component"' has no exported member 'Component'. Did you mean to use 'import Component from "./Component"' instead?`

Match import style to export style. For `export default`:
```ts
import Component from './components/Component';
```

### 7. Non-Existent Store Properties

**Symptom:** `Property 'activeBroker' does not exist on type 'BrokerStore'`

Check the actual store interface. `activeBroker` is on `PortfolioStore`, not `BrokerStore`. Either use the correct store or derive the value from available state.

### 8. `"prediction"` Not in Union Type

**Symptom:** `Type '"prediction"' is not comparable to type '"chart" | "orderbook" | ...'`

Add the missing variant to the discriminated union in shared types:
```ts
type: 'chart' | 'orderbook' | ... | 'broker_status' | 'prediction';
```

## Debugging Workflow

1. **Read ALL error output first** — don't fix one at a time, read the full list
2. **Identify root causes** — many errors cascade from a single root issue (e.g., broken module resolution causes 20+ import errors)
3. **Fix root causes first** — module resolution → type errors → export mismatches
4. **Verify with actual build** — `npm run build --workspace=frontend`, NOT `npm run typecheck` (which may have unrelated errors from root tsconfig)
5. **Don't trust the linter on node_modules errors** — pre-existing `@types/*` errors are common and don't affect the build

## Verification Commands

```bash
# Build shared first (dependency)
npm run build --workspace=shared

# Build frontend (the actual failure point)
npm run build --workspace=frontend

# Full build
npm run build
```

## Native Module Pitfalls (Node 22+ on Windows)

**`better-sqlite3` and similar native modules fail to build on Node 22+ Windows** because node-gyp can't locate MSVC build tools. Symptoms: `gyp ERR! find Python`, `gyp ERR! find MSVC`, or `node-gyp` rebuild hangs for minutes and then errors. This bites every Node 25 LTS user.

**Fix:** use Node's built-in `node:sqlite` (available since Node 22.5 as experimental, stable in Node 25). Drop-in replacement with the same synchronous API:

```ts
import { DatabaseSync } from 'node:sqlite';
const db = new DatabaseSync('./data.db');
db.exec('PRAGMA journal_mode = WAL;');
db.exec('PRAGMA foreign_keys = ON;');
db.exec(`CREATE TABLE IF NOT EXISTS ...`);
const row = db.prepare('SELECT * FROM users WHERE id = ?').get(id);
const rows = db.prepare('SELECT * FROM users').all();
db.prepare('INSERT INTO users (name) VALUES (?)').run(name);
```

API differences from `better-sqlite3` are minimal — same `.run()/.get()/.all()` shape, same `?` placeholders, same WAL/foreign_keys pragmas. Zero install, zero native build, works on every Node 22+ host.

**`node-edge-tts`** has the same problem. Either install `edge-tts` CLI globally (`pip install edge-tts`) and spawn it from Node, or use a different TTS path.

## Local Dev Process Management (Windows MSYS bash)

When the user has multiple dev servers running (e.g. `tsx watch src/index.ts` for API + `vite` for web), **never run `pkill -f tsx` or `taskkill /F` from the agent** — these are destructive and may kill unrelated processes. Use the background-process tool's `kill` action with the specific `session_id` from when the process was started. If the session_id is lost, ask the user to stop the process themselves.

Vite proxy is typically hardcoded to the API port (e.g. `http://localhost:5174`). If you need to run the API on a different port temporarily, make the proxy target overridable:

```ts
// vite.config.ts
proxy: {
  '/api': {
    target: process.env.VITE_API_TARGET || 'http://localhost:5174',
    changeOrigin: true,
  },
},
```

Then start vite with `VITE_API_TARGET=http://localhost:5184 npx vite`. This avoids needing to restart everything when one port is occupied.

## Verifying generated Worker code (files you just wrote/edited)

- A tool-confirmed write (`verified:true`, byte count) proves the bytes landed,
  NOT that the code is correct. Run the artifact before claiming green.
- Write-tool single-file lint runs in a DIFFERENT type context than the repo's
  `tsc -p`: it can report "Pre-existing lint errors" that the real project
  typecheck passes cleanly (and vice versa: `npx not usable` / `LSP tier`
  messages mean no typecheck happened at all). The repo's own typecheck is
  ground truth — run `npm run typecheck` in the worker dir.
- `write_file` refuses stale overwrites: read the current file (every page if
  truncated) before rewriting one you last touched via patches.

## When your output stream corrupts generated content

Repeated patch/write retries of the SAME block keep mangling a file
(zero-width spaces, U+FFFD replacement chars, stray parens, unicode hyphens,
emoji tokens): the culprit is the generation channel, not the file. Stop
retyping the block.

1. Switch the write channel: assemble the file as a list of lines inside
   `execute_code`, strip every non-ASCII char from the payload, THEN write.
2. Repair surgically, not cosmetically: inspect the corruption (byte counts /
   repr of the offending lines), fix exactly that spot with a small Python
   replace — never by re-pasting the whole block (re-pasting re-corrupts).
3. Reuse byte-perfect preamble code from files that already work (loader
   stubs, imports, config) instead of regenerating it.
4. Verify by RUNNING after every write — corruption often lands silently
   (valid-looking file, broken on execution).
5. Bash loops with digits (`for d in 1 2 3`) are a corruption magnet on this
   host — write explicit single commands when loops misbehave.

## Session Reference

See `references/2026-05-30-hermes-trading-build-fix.md` for the complete error transcript and fix sequence from the hermes-trading Cloudflare Pages deployment.

## Cloudflare Workers Deployment

For Workers-specific deployment issues (DO binding validation, wrangler CLI on Windows, pnpm workspace node_modules, SPA-first routing with static assets), see `references/cloudflare-workers-deploy.md`.

The FibStation equities monorepo (`fibstation-equities`) has its own fixed
verification battery (worker-core esbuild suites, repo guard cjs, desk
invariants, deploy+version-ID recording, Access-gated live probes) — see
`references/fibstation-worker-verification.md`.

## Cloudflare Workers WebSocket Proxy

For proxying external WebSocket connections (Alpaca, Binance) through a CF Worker to the browser using WebSocketPair, see `references/cloudflare-workers-websocket-proxy.md`. Covers the proxy class pattern, auth via headers vs messages, and connection limit pitfalls.

## Cloudflare Access gates Worker WS handshakes (2026-08-30)

A Worker behind Cloudflare Access (Zero Trust) returns **302 + `Www-Authenticate: Cloudflare-Access`** on every WS/HTTP request, before the app ever sees the upgrade — `x-desk-bridge-token`-style app headers are ignored. Fix: present `CF-Access-Client-Id` + `CF-Access-Client-Secret` service-token headers, or exempt the path in the Access policy. See `references/cloudflare-access-ws-gate-2026-08-30.md` for header evidence, the diagnostic curl, the standalone `agent_bridge_loop.py` pattern, and the `_WORKER_INGRESS_DESKS` env-key wiring.

## Cloudflare bot detection vs Python urllib (error 1010, 2026-08-30)

Server-side HTTP polling of a Worker (`POST /internal/cycle`, `/status`) works with `curl` but fails from Python `urllib` with `HTTPError 403 error code: 1010` ("The owner of this website has banned your access based on your browser's signature"). Root cause: Cloudflare blocks the default urllib User-Agent (`Python-urllib/3.x`); curl's UA is allowed. Fix — always send explicit browser-ish headers in urllib requests to Workers:

```python
req = urllib.request.Request(http_url, method="POST", headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "application/json",
    "x-desk-bridge-token": token,
    "Content-Type": "application/json",
})
```

Rule of thumb: if a curl call to the same Worker URL succeeds but urllib returns 1010/403 with the identical token, suspect the User-Agent first. This is separate from the Access 302 gate — see `references/cloudflare-access-ws-gate-2026-08-30.md`.

## Session References

- `references/2026-05-30-hermes-trading-build-fix.md` — Build error transcript and fix sequence
- `references/2026-05-30-hermes-trading-update.md` — Major UI overhaul, SPA routing, wrangler.json migration setup
- `references/2026-05-31-hermes-trading-widget-fixes.md` — Widget data fixes: deterministic mock data, API-first with local fallback, MarketCanvas/Screener/News/Fibonacci/Prediction rewrites