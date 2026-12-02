# Headless UI verification for the dashboard (Playwright)

Drive dashboard verification with Playwright, not the browser-use harness — the
harness can wedge on a manual Chrome "Allow remote debugging?" permission
prompt. Headless Edge (`channel: 'msedge'`) is installed and proven on this box.

## Launch recipe (works first try)

```js
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({ headless: true, channel: 'msedge', args: ['--no-proxy-server'] });
```

- Playwright lives at `C:/Users/germi/Desktop/fibstation-equities/frontend/node_modules/playwright`
  — it is NOT installed in every checkout; require it from that path.
- `--no-proxy-server` is REQUIRED: the system proxy intercepts localhost, so
  127.0.0.1:5000 fails with ERR_CONNECTION_REFUSED / ERR_PROXY_CONNECTION_FAILED
  even though curl succeeds from the same shell.
- Env values for the existing suite (`PLAYWRIGHT_MODULE`, `SCREENSHOT_DIR`) in
  BACKSLASH Windows form — a forward-slash value failed with MODULE_NOT_FOUND.
- Run the suite from its checkout (`cd <worktree> && node scripts/tests/…`):
  passing the node entry script as an MSYS-expanded `/c/Users/...` path fails
  MODULE_NOT_FOUND.
- `SCREENSHOT_DIR`: use `%LOCALAPPDATA%/Temp/...`, not a .codex visualizations dir.

## Two-tier verification pattern

1. **Fixture suite** — `scripts/tests/test_dynamic_focus_browser.cjs` (in
   fibstation-equities) is the template to copy:
   - route-intercept the app origin and serve files from disk (fulfill with
     `path`, correct content-type per extension);
   - stub `/api/*` with `{ state: 'unavailable', ... }` JSON;
   - route-abort external scripts (`s3.tradingview.com`) so tests stay hermetic;
   - expose the app instance via an init script that wraps the global module
     (`Object.defineProperty(window, 'FIBDynamic', { set })`) into
     `window.__fixtureApp` — the only way to reach setState from the test;
   - seed synthetic movers/state, then assert DOM counts, focus behavior,
     socket-count stability across mode toggles, and viewport/theme screenshots.
2. **Live check** against `http://127.0.0.1:5000`:
   - wait for the real page's clock-control button with a LONG timeout
     (first data load can take ~90s);
   - click the real mode toggle, assert the stage mounts, count mover rows and
     require REAL symbols (fixture names prove nothing live);
   - collect `pageerror` events and assert zero;
   - screenshot both modes for visual review.

Fixture success is never live proof; live symbol/count/error evidence is.

## ESM-based suites (`tests/*.mjs`) resolve playwright differently

ESM `import()` of a directory path (e.g. `PLAYWRIGHT_MODULE` pointing at
`.../node_modules/playwright`) fails `ERR_UNSUPPORTED_DIR_IMPORT`. For
`browser.mjs`-style suites run `npm ci` in that checkout's `frontend/` and let
the default `import 'playwright'` resolve from its own node_modules. The CJS
`require()` form used by `scripts/tests/*.cjs` DOES accept the directory path.
The browser suite also needs the loopback preview server running
(`node tools/serve.mjs` on :4173, started in a background session, killed
after) — it exits with ERR_CONNECTION_REFUSED if the server is absent.

## Flake tolerance

A cold first run can time out (browser spawn + first-page load). One timeout
is not a regression: rerun before diagnosing, and treat it as real only when
it repeats across consecutive runs.
