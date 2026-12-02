# Serve the React SPA — exact changes (corrected 2026-07-17)

All paths relative to `~/OneDrive/Desktop/fib-station-main`.

**CRITICAL**: Before ANY rebuild, back up `dist/`:
```bash
cp -r dist dist-backup-$(date +%Y%m%d)
```

## 1. INDEX_FILE (scripts/windows_fib_station_server.py, ~line 82)

Replace:
```python
INDEX_FILE = PROJECT_ROOT / "index.html"
```
With (three-way preference: React SPA → legacy build → raw):
```python
# Serve the built React SPA (Vite output) so persistence (localStorage) and
# live /api/hermes data wiring are active. The React build emits index.react.html
# (from index.react.html entry); fall back to the legacy single-file app only
# if neither built index exists.
_DIST_DIR = PROJECT_ROOT / "dist"
_REACT_INDEX = _DIST_DIR / "index.react.html"
_DIST_INDEX = _DIST_DIR / "index.html"
INDEX_FILE = (
    _REACT_INDEX if _REACT_INDEX.is_file()
    else _DIST_INDEX if _DIST_INDEX.is_file()
    else PROJECT_ROOT / "index.html"
)
```

## 2. /assets/ static route (in do_GET, BEFORE `requested = path.lstrip("/")`)

```python
        # Serve the built SPA's hashed bundle from /dist/assets/* (Vite output)
        if path.startswith("/assets/"):
            candidate = (_DIST_DIR / "assets" / path[len("/assets/"):]).resolve()
            try:
                candidate.relative_to(_DIST_DIR)
            except ValueError:
                self._send_json({"error": "Invalid path"}, 400)
                return
            if candidate.exists() and candidate.is_file():
                self._send_file(candidate)
                return
            self._send_json({"error": "Not found"}, 404)
            return
```

**PITFALL**: The path join MUST be `_DIST_DIR / "assets" / path[len("/assets/"):]`.
Using `_DIST_DIR / path[len("/assets/"):]` strips the `assets/` prefix and 404s.

## 3. Index-preference override (in do_GET, AFTER `candidate = (PROJECT_ROOT / requested).resolve()`)

```python
        requested = path.lstrip("/") or "index.html"
        candidate = (PROJECT_ROOT / requested).resolve()
        # Prefer the built React SPA index over the legacy single-file app
        if candidate == (PROJECT_ROOT / "index.html") and _REACT_INDEX.is_file():
            candidate = _REACT_INDEX
```

Without this, the legacy `PROJECT_ROOT/index.html` (325 KB `x-dc` app) is served
even when the React SPA is built in `dist/`.

## 4. React.lazy in src/App.tsx

Imports (replace static imports of the two heavy views):
```tsx
import React, { useState, useEffect, Suspense, lazy } from 'react';
// remove: import BacktestResultsPage from './components/BacktestResultsPage';
// remove: import PremiumBacktestDashboard from './components/PremiumBacktestDashboard';
const BacktestResultsPage = lazy(() => import('./components/BacktestResultsPage'));
const PremiumBacktestDashboard = lazy(() => import('./components/PremiumBacktestDashboard'));
```

Render (wrap the conditionally-shown views):
```tsx
{showPremiumBacktest ? (
  <Suspense fallback={<div className="p-f21 text-slate-500 font-mono text-sm">Loading premium backtest…</div>}>
    <PremiumBacktestDashboard agents={agents} onBack={handleBackToDashboard} />
  </Suspense>
) : showResults ? (
  <Suspense fallback={<div className="p-f21 text-slate-500 font-mono text-sm">Loading backtest results…</div>}>
    <BacktestResultsPage agents={agents} isDark={isDark} onBack={handleBackToDashboard} />
  </Suspense>
) : ( /* main dashboard */ )}
```

## 5. Rebuild + restart

**Two vite configs, two different apps:**
- `vite.config.ts` (default) → builds the **legacy `x-dc` app** from root `index.html`
- `vite.react.config.ts` → builds the **React SPA** from `index.react.html`

To build the React SPA:
```bash
cd ~/OneDrive/Desktop/fib-station-main
npm install        # node_modules often absent — required before build
npx vite build --config vite.react.config.ts --outDir dist --emptyOutDir
# kill old server on 5000, then:
python scripts/windows_fib_station_server.py --port 5000 --host 127.0.0.1
```

To restore the legacy app (if you need to roll back):
```bash
npx vite build --outDir dist --emptyOutDir --config vite.config.ts
```

## 6. Verify

```bash
bash scripts/verify-endpoints.sh
# then open http://127.0.0.1:5000 — confirm live data + localStorage persistence
```
