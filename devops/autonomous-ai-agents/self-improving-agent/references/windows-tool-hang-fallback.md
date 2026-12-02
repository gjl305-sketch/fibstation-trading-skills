# Windows Tool Hang Fallback Patterns

## Overview
When `terminal()` and `browser_navigate()` both hang on Windows (MSYS/Chrome process-lifecycle issues), use these fallback strategies to continue work.

## Fallback Chain

### Browser Hang → Static Analysis
When `browser_navigate` times out (60s, 3+ attempts):

```bash
# 1. Fetch HTML
curl -sL https://example.com/ | head -c 30000

# 2. Download JS bundle (find the script src in HTML)
curl -sL https://example.com/assets/index-XXXXX.js > /tmp/bundle.js

# 3. Extract API endpoints
grep -oP '(?:fetch|axios)\s*\(\s*["'"'"'][^"'"'"']+["'"'"']' /tmp/bundle.js | sort -u

# 4. Check for security issues
grep -oP '(?:key|secret|token|password)\s*[=:]\s*["'"'"'][A-Za-z0-9_\-]{8,}["'"'"']' /tmp/bundle.js
grep -c 'eval(' /tmp/bundle.js
grep -c '\.innerHTML' /tmp/bundle.js
grep -c 'console\.\(log\|debug\)' /tmp/bundle.js

# 5. Probe API endpoints
for endpoint in "/api/x" "/api/y"; do
  echo -n "$endpoint -> "
  curl -s -o /dev/null -w "HTTP %{http_code}" "https://example.com$endpoint"
  echo
done

# 6. Get full API response
curl -s "https://example.com/api/portfolio" | python3 -c "import json,sys; d=json.load(sys.stdin); print(json.dumps(d, indent=2))"
```

### Terminal Hang → File/Process Tools
When `terminal()` times out (even `echo hello` hangs):

1. Use `write_file` to create files directly
2. Use `read_file` to read files
3. Use `process(action='list')` to check background processes
4. Use `execute_code` for Python scripts (uses its own subprocess, independent of terminal)
5. Compile reports from data already gathered — do NOT wait for terminal

### Both Hung → Execute Code
`execute_code` runs Python in its own subprocess and is independent of both browser and terminal:

```python
from hermes_tools import terminal, read_file, write_file
# Use terminal() inside execute_code — it works here even when
# the main terminal tool is hung
```

## When to Use This Pattern
- 2+ consecutive tool timeouts with no output
- `echo hello` times out (confirms shell hang, not command issue)
- Browser `browser_navigate` times out 3+ times on same URL

## What NOT to Do
- Do NOT retry the same hung tool call
- Do NOT report "tool broken" — it's a process-lifecycle issue, not a tool bug
- Do NOT block the task — switch to fallback immediately