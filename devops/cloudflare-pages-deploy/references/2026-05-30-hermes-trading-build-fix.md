# Hermes Trading — Cloudflare Build Fix (2026-05-30)

## Initial Error Log

```
src/App.tsx(8,10): error TS2614: Module '"./components/Chat/ChatPanel"' has no exported member 'ChatPanel'
src/App.tsx(9,10): error TS2614: Module '"./components/Analytics/FibonacciPanel"' has no exported member 'FibonacciPanel'
src/App.tsx(10,10): error TS2614: Module '"./components/Analytics/PredictionPanel"' has no exported member 'PredictionPanel'
src/App.tsx(29,13): error TS2322: Type '() => () => JSX.Element' is not assignable to type 'FC<...>'
src/App.tsx(33,11): error TS2339: Property 'layouts' does not exist on type 'DashboardStore'
src/components/Chat/ChatPanel.tsx(5,34): error TS2307: Cannot find module '@hermes/shared'
src/hooks/useAlerts.ts(4,33): error TS2307: Cannot find module '@hermes/shared'
src/hooks/useMarketData.ts(5,39): error TS2307: Cannot find module '@hermes/shared'
src/services/wsService.ts(1,43): error TS2307: Cannot find module '@hermes/shared'
src/stores/dashboardStore.ts(5,10): error TS2307: Cannot find module '@hermes/shared'
... (20+ more "Cannot find module '@hermes/shared'" errors)
src/services/api.ts(3,30): error TS2339: Property 'env' does not exist on type 'ImportMeta'
src/services/wsService.ts(31,28): error TS2339: Property 'env' does not exist on type 'ImportMeta'
npm error workspace @hermes/api@0.1.0 — Missing script: "build"
```

## Root Causes & Fixes

### 1. `@hermes/shared` Module Resolution (20+ errors)

**Root cause:** `frontend/tsconfig.json` lacked path mapping for `@hermes/shared`, and `vite.config.ts` lacked resolve alias.

**Fix:**
- `frontend/tsconfig.json` — added `"@hermes/shared": ["../shared/src/index"]` to `paths`
- `frontend/vite.config.ts` — added `'@hermes/shared': path.resolve(__dirname, '../shared/src/index')` to resolve.alias
- `shared/src/index.ts` — fixed `export * from './types'` → `export * from './types/index'` (directory barrel)

### 2. Named vs Default Export Mismatch (3 errors)

**Root cause:** App.tsx used named imports (`import { ChatPanel }`) for components that use `export default`.

**Fix:** Changed to default imports in App.tsx:
```ts
import ChatPanel from './components/Chat/ChatPanel';
import FibonacciPanel from './components/Analytics/FibonacciPanel';
import PredictionPanel from './components/Analytics/PredictionPanel';
```

### 3. DashboardStore API Mismatch (2 errors)

**Root cause:** Store defined `layout: DashboardLayout` (singular) but App.tsx expected `layouts: DashboardLayout[]` + `activeLayout: string`.

**Fix:** Rewrote store to wrap layout in array with `activeLayout` tracking.

### 4. Missing `build` Script on API Package

**Root cause:** `api/package.json` had no `build` script. All workspaces must have one.

**Fix:** Added `"build": "wrangler deploy src/index.ts --dry-run --outdir=dist"`

### 5. ImportMeta.env Type Errors (2 errors)

**Root cause:** No Vite env type declarations.

**Fix:** Created `frontend/src/vite-env.d.ts` with `ImportMetaEnv` interface.

### 6. `fullContent` Out of Scope in ChatPanel

**Root cause:** `let fullContent` declared inside `try` block but referenced in `catch` block.

**Fix:** Moved declaration before `try`.

### 7. Missing `id` Field on ChatMessage Objects (3 errors)

**Root cause:** `ChatMessage` interface requires `id: string`, but code created objects without it.

**Fix:** Added `id: crypto.randomUUID()` to all ChatMessage构造s.

### 8. `activeBroker` Not on BrokerStore (1 error)

**Root cause:** `activeBroker` exists on `PortfolioStore`, not `BrokerStore`.

**Fix:** Removed from BrokerStore destructure, hardcoded `'alpaca'` as default.

### 9. Implicit `any` Types Across Components (~10 errors)

**Root cause:** Callbacks and `.map()` calls lacked type annotations.

**Fix:** Added explicit types: `(msg: ChatMessage, idx: number)`, `(w: WidgetConfig)`, `(p: Position)`, etc.

### 10. Missing `'prediction'` in WidgetConfig Union (1 error)

**Root cause:** Widget type union didn't include `'prediction'`.

**Fix:** Added `'prediction'` to the union in `shared/src/types/ui.ts`.

### 11. UseAlerts: Missing `useState` Import (2 errors)

**Root cause:** `useState` was used but not imported.

**Fix:** Added `useState` to React import. Also fixed `useStateForTriggered` usage — it's a function, not a hook, so needed `useState<PriceAlert[]>(useStateForTriggered(alerts))`.

### 12. PriceData Index Signature (2 errors in useMarketData)

**Root cause:** `PriceData` had explicit fields but callback expected `[k: string]: unknown`.

**Fix:** Added `[key: string]: unknown` to `PriceData` interface.

### 13. `MarketContext` Not Exported from Shared (1 error)

**Root cause:** `chatService.ts` imported `MarketContext` from `@hermes/shared` but it wasn't defined.

**Fix:** Added `MarketContext` interface to `shared/src/types/ui.ts`.

## Build Time

Frontend build: ~10 seconds for 1631 modules (Vite 5.4.21).

## Key Debugging Insight

The root-level `npm run typecheck` script showed ~100 errors (including `Set` not found, `find` not on arrays, etc.) that were **pre-existing/unrelated** to the actual Cloudflare build. The Cloudflare build runs `tsc && vite build` per-workspace with the workspace's own tsconfig. Always test with `npm run build --workspace=<pkg>` rather than the root typecheck script.