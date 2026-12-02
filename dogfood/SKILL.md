---
name: dogfood
description: "Exploratory QA of web apps: find bugs, evidence, reports."
version: 1.0.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [qa, testing, browser, web, dogfood]
    related_skills: []
---

# Dogfood: Systematic Web Application QA Testing

## Overview

This skill guides you through systematic exploratory QA testing of web applications using the browser toolset. You will navigate the application, interact with elements, capture evidence of issues, and produce a structured bug report.

## Prerequisites

- Browser toolset must be available (`browser_navigate`, `browser_snapshot`, `browser_click`, `browser_type`, `browser_vision`, `browser_console`, `browser_scroll`, `browser_back`, `browser_press`)
- A target URL and testing scope from the user

## Inputs

The user provides:
1. **Target URL** — the entry point for testing
2. **Scope** — what areas/features to focus on (or "full site" for comprehensive testing)
3. **Output directory** (optional) — where to save screenshots and the report (default: `./dogfood-output`)

## Workflow

Follow this 5-phase systematic workflow:

### Phase 1: Plan

1. Create the output directory structure:
   ```
   {output_dir}/
   ├── screenshots/       # Evidence screenshots
   └── report.md          # Final report (generated in Phase 5)
   ```
2. **Check deployment freshness first**: GET the app's `/health` (or equivalent) and compare the reported build revision against the repo HEAD (`gh api repos/OWNER/REPO/compare/main...SHA -q .status`). QA findings against a stale build may be already-fixed bugs, and missing features may just be undeployed work — report the drift itself as a High finding instead of chasing ghosts.
3. Identify the testing scope based on user input.
3. Build a rough sitemap by planning which pages and features to test:
   - Landing/home page
   - Navigation links (header, footer, sidebar)
   - Key user flows (sign up, login, search, checkout, etc.)
   - Forms and interactive elements
   - Edge cases (empty states, error pages, 404s)

### Phase 2: Explore (Frontend)

For each page or feature in your plan:

1. **Navigate** to the page:
   ```
   browser_navigate(url="https://example.com/page")
   ```

2. **Take a snapshot** to understand the DOM structure:
   ```
   browser_snapshot()
   ```

3. **Check the console** for JavaScript errors:
   ```
   browser_console(clear=true)
   ```
   Do this after every navigation and after every significant interaction. Silent JS errors are high-value findings.

4. **Take an annotated screenshot** to visually assess the page and identify interactive elements:
   ```
   browser_vision(question="Describe the page layout, identify any visual issues, broken elements, or accessibility concerns", annotate=true)
   ```
   The `annotate=true` flag overlays numbered `[N]` labels on interactive elements. Each `[N]` maps to ref `@eN` for subsequent browser commands.

5. **Test interactive elements** systematically:
   - Click buttons and links: `browser_click(ref="@eN")`
   - Fill forms: `browser_type(ref="@eN", text="test input")`
   - Test keyboard navigation: `browser_press(key="Tab")`, `browser_press(key="Enter")`
   - Scroll through content: `browser_scroll(direction="down")`
   - Test form validation with invalid inputs
   - Test empty submissions

6. **After each interaction**, check for:
   - Console errors: `browser_console()`
   - Visual changes: `browser_vision(question="What changed after the interaction?")`
   - Expected vs actual behavior

### Phase 2.5: Backend & API Endpoint Testing

For apps with a backend (SPAs with API routes, Cloudflare Workers, etc.), test the API surface independently of the frontend. Many critical bugs (auth bypass, data leaks, missing routes) are invisible from the UI alone.

**Step 1: Enumerate API endpoints from the frontend bundle.**

```bash
# Download the main JS bundle and grep for fetch/axios calls
curl -s https://example.com/assets/index-XXXXX.js > /tmp/bundle.js
grep -oP '(?:fetch|axios)\s*\(\s*["`'"'"'][^"`'"'"']+["`'"'"']' /tmp/bundle.js
```

Also extract endpoints from the HTML source and route configuration files if accessible.

**Step 2: Probe each endpoint.**

For every discovered endpoint, test:
```bash
# Basic reachability
curl -s -o /dev/null -w "HTTP %{http_code}" "https://example.com/api/endpoint"

# Response body (first 500 chars)
curl -s "https://example.com/api/endpoint" | head -c 500

# Auth bypass — same request with no credentials
curl -s -H "Origin: https://evil.com" "https://example.com/api/sensitive"
```

Record which endpoints return 200 vs 404 vs 403. **404s from endpoints the frontend calls are High-severity functional bugs.** Endpoints returning sensitive data without auth are Critical security bugs.

**Step 3: Classify security findings.**

Use the "Security" category from the issue taxonomy. Key patterns:
- **Unauthenticated data exposure**: API returns financial data, PII, credentials, or chat history without requiring auth → Critical
- **Internal state leakage**: Endpoints expose infrastructure details (Durable Object state, strategy configs, tool lists) → High
- **Missing routes**: Frontend calls endpoints that don't exist in the backend → High (functional)
- **CSP weaknesses**: `unsafe-inline`, `unsafe-eval` in Content-Security-Policy → Medium

See `references/api-security-testing.md` for the full testing checklist.

### Phase 2.6: Static Bundle Analysis

Download the production JS bundle and analyze it for issues that runtime testing misses. This catches hardcoded secrets, dead code, and configuration problems.

```bash
curl -s https://example.com/assets/index-XXXXX.js > /tmp/bundle.js
```

**Check for:**

| Pattern | Grep command | Severity if found |
|---------|-------------|-------------------|
| Hardcoded API keys/tokens | `grep -oP '(?:key\|secret\|token\|password)\s*[=:]\s*["'"'"'][A-Za-z0-9_-]{8,}["'"'"']'` | Critical |
| Hardcoded external URLs | `grep -oP 'https?://[a-zA-Z0-9._/-]+' bundle.js \| sort -u` | Low-Medium |
| Empty catch blocks | `grep -oP '\.catch\s*\(\s*\(\)\s*=>\s*\{\s*\}\)'` | Medium |
| console.log in production | `grep -c 'console\.\(log\|debug\)' bundle.js` | Low |
| innerHTML usage | `grep -c '\.innerHTML' bundle.js` | Medium |
| eval() usage | `grep -c 'eval(' bundle.js` | High |
| TODO/FIXME comments | `grep -oP '(TODO\|FIXME\|HACK\|XXX)[^"'"'"']{0,80}'` | Low |
| Math.random for IDs | `grep -oP 'Math\.random\(\)\.toString\(36\)'` | Low |

**CSP policy analysis** (from HTML `<meta>` or response headers):
```bash
curl -s https://example.com/ | grep -oP "script-src[^;\"]*"
```

Flag `unsafe-inline` and `unsafe-eval` as Medium security issues.

### Phase 3: Collect Evidence

For every issue found:

1. **Take a screenshot** showing the issue:
    ```
    browser_vision(question="Capture and describe the issue visible on this page", annotate=false)
    ```
   Copy the capture into `{output_dir}/screenshots/` IMMEDIATELY with a descriptive filename before the next capture — headless harnesses return the same temp path every time and silently overwrite the previous screenshot, losing all but the last piece of visual evidence.
   `capture_screenshot()` may return a path OUTSIDE the agent workspace (a harness tmp dir) and the workspace dir itself can be empty — do not glob the workspace for the file. Print/capture the function's returned path and pass THAT exact path to vision_analyze; a stale or guessed path fails as 'media file not found'.

2. **Record the details**:
   - URL where the issue occurs
   - Steps to reproduce
   - Expected behavior
   - Actual behavior
   - Console errors (if any)
   - Screenshot path

3. **Classify the issue** using the issue taxonomy (see `references/issue-taxonomy.md`):
   - Severity: Critical / High / Medium / Low
   - Category: Functional / Visual / Accessibility / Console / UX / Content

### Phase 4: Categorize

1. Review all collected issues.
2. De-duplicate — merge issues that are the same bug manifesting in different places.
3. Assign final severity and category to each issue.
4. Sort by severity (Critical first, then High, Medium, Low).
5. Count issues by severity and category for the executivo summary.

### Phase 5: Report

Generate the final report using the template at `templates/dogfood-report-template.md`.

The report must include:
1. **Executive summary** with total issue count, breakdown by severity, and testing scope
2. **Per-issue sections** with:
   - Issue number and title
   - Severity and category badges
   - URL where observed
   - Description of the issue
   - Steps to reproduce
   - Expected vs actual behavior
   - Screenshot references (use `MEDIA:<screenshot_path>` for inline images)
   - Console errors if relevant
3. **Summary table** of all issues
4. **Testing notes** — what was tested, what was not, any blockers

Save the report to `{output_dir}/report.md`.

## Tools Reference

### Browser Tools (frontend testing)
| Tool | Purpose |
|------|---------|
| `browser_navigate` | Go to a URL |
| `browser_snapshot` | Get DOM text snapshot (accessibility tree) |
| `browser_click` | Click an element by ref (`@eN`) or text |
| `browser_type` | Type into an input field |
| `browser_scroll` | Scroll up/down on the page |
| `browser_vision` | Screenshot + AI analysis; use `annotate=true` for element labels |
| `browser_console` | Get JS console output and errors |

### Terminal Tools (backend/API/static analysis)
| Tool | Purpose |
|------|---------|
| `curl` | Probe API endpoints, fetch HTML/JS bundles, check response codes |
| `grep -oP` | Extract patterns from JS bundles (endpoints, secrets, errors) |
| `terminal` | Run shell commands for batch endpoint testing |

## Tips

- **Windows Chrome crashes**: Auto-launched Chrome on Windows may exit early with exit code 0. This is environmental, not a tool bug. See `references/windows-chrome-crash.md` for workarounds.
- **Browser tool fallback:** If `browser_*` tools fail (Chrome crashes, empty snapshots on SPAs), you have TWO fallback options:
  1. **Static analysis** (always works): Use `curl` + JS bundle download. See `references/browser-fallback-curl-static-analysis.md`.
  2. **Interactive CDP testing** (full browser replacement): Use local Chrome headless + CDP protocol via Python websockets. See `references/browser-fallback-cdp-interactive.md`. This handles navigation, clicks, keyboard input, screenshots, and console error collection -- everything the browser tool would do.
  
  Prefer CDP interactive testing when you need to verify interactive behavior (forms, navigation, button states). Use static analysis for API routes, hardcoded data, and security checks.
- **Always check `browser_console()` after navigating and after significant interactions.** Silent JS errors are among the most valuable findings.
- **Use `annotate=true` with `browser_vision`** when you need to reason about interactive element positions or when the snapshot refs are unclear.
- **Test with both valid and invalid inputs** — form validation bugs are common.
- **Scroll through long pages** — content below the fold may have rendering issues.
- **Test navigation flows** — click through multi-step processes end-to-end.
- **Check responsive behavior** by noting any layout issues visible in screenshots.
- **Don't forget edge cases**: empty states, very long text, special characters, rapid clicking.
- When reporting screenshots to the user on messaging platforms (Telegram, Discord, Slack), include `MEDIA:<screenshot_path>` so they can see the evidence inline. On CLI, just state the file path — `MEDIA:` tags render as literal text on CLI.
- **SPA path vs hash routing**: If the app uses hash routing (`#/page`), test that path-based URLs (`/page`) either work (via SPA fallback) or fail gracefully with a helpful message, not a raw 404.
- **Always test API endpoints independently of the frontend.** The frontend may silently fail or show "DISCONNECTED" while the backend exposes data to anyone. Curl each discovered endpoint with no auth.
- **Server-side HTTP apps on Windows BaseHTTPRequestHandler**: route discovery needs `search_files("def do_GET|def do_POST|path ==|path.startswith")`, not Flask decorator greps. Grep special-char patterns in ripgrep frequently error on unclosed groups; use execute_code+open()/re instead of the shell.
- **Supervisor/park states**: editing a supervisor's persisted state JSON does NOT change a running supervisor's in-memory flags. Check its log for whether restart is per-cycle or load-once before assuming a state edit will take effect.
- **Session-cookie-gated endpoints**: a plain curl gets 403 while the browser (with cookies) gets 200. When a UI shows UNAVAILABLE but the API returns data with a session, test from the browser context with credentials:include before concluding the backend is broken.
- **Headless harness interaction pitfalls** (apply when driving via browser_exec/CDP):
  - Filter elements by `offsetParent` misses `position:fixed` overlays (fixed elements have `offsetParent === null`) and anything inside a cross-origin iframe. Probe with `getBoundingClientRect()` + `getComputedStyle(e).position` instead, and remember cross-origin overlay content is invisible to `document.querySelector` — you cannot close it from the parent document.
  - Read `window.devicePixelRatio` before coordinate clicking; CDP `Input.dispatchMouseEvent` takes CSS-pixel coordinates, so DPR≠1 silently shifts every click. Get the exact element rect via JS before clicking small hitboxes (✕ buttons ~14px); when the click still fails, retry once with DPR-scaled coordinates and try an `Escape` keypress before reporting a close button as broken — a missed click or a coordinate-scale artifact is not a bug, and retracting a wrong finding costs credibility. Same discipline for empty/broken surfaces: before finalizing such a finding, re-test with a second input modality and rule out a plausible data-state explanation (no fills yet this session, post-close staleness) — 'unverifiable right now' is a valid verdict; label it that instead of guessing severity.
  - Some UIs ignore synthetic `change`/`input` events on native selects — drive real input via CDP mouse press on the select + `ArrowDown` + `Enter` key events.
  - To submit a form/chat reliably, `focus()` the input and dispatch `KeyboardEvent('keydown', {key:'Enter', keyCode:13})` directly on that element via JS; verify the submission actually landed by checking `performance.getEntriesByType('resource')` for the resulting API POST (e.g. `/api/chat`, `/api/ag-ui`) — an empty UI or a global Enter that hit the wrong focused element proves nothing either way.
- **Download and grep the production JS bundle.** It reveals hardcoded URLs, empty catch blocks, console.log pollution, and CSP weaknesses that runtime testing alone misses. See `references/static-bundle-analysis.md`.