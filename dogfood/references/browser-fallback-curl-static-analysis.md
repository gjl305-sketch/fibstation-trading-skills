# Browser Fallback: Static Analysis via curl + JS Bundle Download

When `browser_*` tools fail entirely (Browserbase unavailable, Chrome crashes, "empty page" snapshots on SPAs), fall back to static analysis with `curl`. This works for JS-rendered SPAs where the HTML shell is minimal but the JS bundle contains the full application.

## When to Use

- `browser_snapshot()` returns `(empty page)` on a known-valid URL
- `browser_navigate()` succeeds but subsequent interactions fail
- Chrome crashes silently during browser sessions

## Workflow

1. **Download HTML shell:** `curl -sL https://example.com/ -o /tmp/page.html`
2. **Find JS bundle URL:** `grep -oP 'src="(/assets/[^"]+\.js)"' /tmp/page.html`
3. **Download bundle:** `curl -sL "https://example.com/assets/index-BUNDLE.js" -o /tmp/app.js`
4. **Search API routes:** `grep -oP '"/api/[^"]*"' /tmp/app.js | sort -u`
5. **Search fetch calls:** `grep -oP 'fetch\("([^"]+)"' /tmp/app.js | sort -u`
6. **Test each endpoint** with curl (GET, POST with valid + invalid + malformed JSON, wrong method)
7. **Search hardcoded data:** grep for prices ($X.XX), mock markers, titles, status metrics
8. **Security scan:** Check for secrets, TODOs, console.logs, external URLs, env var leaks
9. **HTTP behavior:** Test all routes for status codes, check security headers, CORS headers, content-types

## Key Grep Patterns

```bash
# All API routes
grep -oP '"/api/[^"]*"' /tmp/app.js | sort -u

# Hardcoded prices
grep -oP '\$[0-9]+\.[0-9]+' /tmp/app.js | sort -u

# Hardcoded content (titles, labels)
grep -oP '"title":.{0,100}' /tmp/app.js | head -20

# Security - leaked secrets (filter out false positives)
grep -oP '(sk-|pk-|api[_-]?key|secretKey)[^"]{0,50}' /tmp/app.js | grep -v 'react\|tokenize'

# Dev artifacts in production
grep -c -i 'TODO\|FIXME\|HACK\|XXX' /tmp/app.js
grep -c 'console\.log' /tmp/app.js

# Client-side routes (React Router)
grep -oP 'path:"[^"]*"' /tmp/app.js | sort -u

# External service URLs
grep -oP '"https?://[^"]*"' /tmp/app.js | grep -v 'fonts\.\|reactjs\.org' | sort -u
```

## Limitations vs Browser Testing

Static analysis finds: API routes, hardcoded data, security issues, HTTP behavior, bundle composition.
Static analysis MISSES: visual layout, interactive flows, responsive behavior, real-time updates, drag-and-drop.
Log the gap in the report's "Not Tested" section.

## Tips

- If `browser_navigate()` returns ONE good snapshot before crashing, extract ALL visible data from it immediately
- Minified JS has intact string literals -- grep works perfectly for routes, data, labels
- A 300KB bundle has ~10K-30K unique strings; start targeted (`/api/`, `$`, `title:`) before broad scans
- This finds ~60-70% of what browser testing finds

## Real Example (2026-05-31)

Used on hermes-trading.gjl305.workers.dev when Browserbase crashed. Found: 3 working APIs out of ~8 expected, all market data and news hardcoded, no security headers, no leaked secrets, all routes return 200 SPA shell.
