# Static JS Bundle Analysis

Techniques for finding issues in production JavaScript bundles without running them.

## Bundle Discovery

```bash
# Find JS bundles from HTML
curl -s https://example.com/ | grep -oP 'src="(/assets/[^"]+\.js)"'

# Common patterns: /assets/index-HASH.js, /assets/vendor-HASH.js
# Download the main bundle (usually the largest one)
curl -s "https://example.com/assets/index-XXXXX.js" > /tmp/bundle.js
echo "Bundle size: $(wc -c < /tmp/bundle.js) bytes"
```

## Grep Patterns

### Security Issues
```bash
# Hardcoded API keys, tokens, secrets (Critical if found)
grep -oP '(?:api[_-]?key|secret|token|password|credentials)\s*[=:]\s*["'"'"'][A-Za-z0-9_-]{8,}["'"'"']' /tmp/bundle.js

# Hardcoded URLs (may reveal internal infrastructure)
grep -oP 'https?://[a-zA-Z0-9._:/-]+' /tmp/bundle.js | sort -u

# WebSocket URLs
grep -oP 'wss?://[a-zA-Z0-9._:/-]+' /tmp/bundle.js

# Localhost/internal references
grep -oP '(?:localhost|127\.0\.0\.1|0\.0\.0\.0):\d+' /tmp/bundle.js
```

### Code Quality Issues
```bash
# Empty catch blocks (silent error swallowing)
grep -oP '.{0,60}\.catch\(\(\)\s*=>\s*\{\}\).{0,60}' /tmp/bundle.js

# console.log/debug/info left in production
grep -c 'console\.\(log\|debug\|info\)' /tmp/bundle.js

# innerHTML usage (XSS risk)
grep -oP '.{0,40}\.innerHTML.{0,40}' /tmp/bundle.js

# eval() usage (XSS risk)
grep -c 'eval(' /tmp/bundle.js

# TODO/FIXME/HACK comments
grep -oP '(TODO|FIXME|HACK|XXX)[^"'"'"']{0,80}' /tmp/bundle.js
```

### Architecture Insights
```bash
# All API endpoints the frontend calls
grep -oP '/api/[a-zA-Z0-9_/-]+' /tmp/bundle.js | sort -u

# React/framework version indicators
grep -oP 'react@[\d.]+' /tmp/bundle.js | head -3

# External dependencies loaded
grep -oP 'https://esm\.sh/[^"'"'"']+' /tmp/bundle.js | sort -u
```

## CSP Analysis

```bash
# Extract CSP from HTML meta tag or response header
curl -s https://example.com/ | grep -oP 'content="default-src[^"]*"'

# Check for dangerous directives
# - 'unsafe-inline' in script-src → allows inline JS (XSS risk)
# - 'unsafe-eval' in script-src → allows eval() (XSS risk)
# - img-src https: → allows any HTTPS image (data exfil risk)
# - connect-src * or https: → allows requests to any origin
```

## React-Specific Checks

```bash
# Find lazy-loaded chunks (may reveal page structure)
grep -oP '"assets/[^"]+\.js"' /tmp/bundle.js | sort -u

# Find error boundaries (good: they exist; bad: they swallow errors)
grep -oP '.{0,40}ErrorBoundary.{0,40}' /tmp/bundle.js

# Find environment variable usage
grep -oP 'import\.meta\.env\.[A-Z_]+' /tmp/bundle.js | sort -u
```

## Interpreting Results

- **Hardcoded secrets in bundle**: These are visible to ANY user who views source. Critical — must be moved to server-side env vars or Worker secrets.
- **Empty catch blocks**: May hide real failures. At minimum, should log. Medium if in user-facing flows.
- **console.log in production**: Not a security risk but clutters user consoles and may leak internal state. Low.
- **innerHTML**: XSS vector if any user-controlled data reaches it. Medium-High depending on context.
- **unsafe-eval in CSP**: Negates most XSS protections. Medium.
