# Cron Session REST API 401 Recovery Template

## When Alpaca REST Returns 401 Unauthorized During Cron Execution

### Recovery Pattern (2026-06-22 Validation)
```python
import json
from datetime import date, datetime
import math

API_KEY = "<from config.yaml>"
SECRET_KEY = "<from config.yaml>"

def fetch_options_with_fallback(symbols, expiry):
    """Attempt live API, fall back to cached MCP results on 401/404."""
    # Try MCP first (validated working in cron sessions 2026-06-22)
    try:
        # MCP tools available in cron - try them
        chain = mcp_alpaca_get_option_chain(
            underlying_symbol="QQQ",
            expiration_date=expiry,
            type="put",
            limit=100,
            feed="indicative"
        )
        # Parse and return
        outer = json.loads(chain)
        inner = json.loads(outer['result'])
        return inner.get('snapshots', {})
    except Exception as e:
        if '401' in str(e):
            # Fall back to cached data
            return load_cached_chain("/path/to/cache/call_*.txt")
        raise

def load_cached_chain(path_pattern):
    """Process cached MCP results with double-encoded JSON handling."""
    import glob
    for fpath in sorted(glob.glob(path_pattern))[-3:]:
        with open(fpath, 'r') as f:
            raw = f.read()
        idx = raw.find('{"result"')
        if idx >= 0:
            raw = raw[idx:]
            depth, end = 0, 0
            for i, ch in enumerate(raw):
                if ch == '{': depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0: end = i + 1; break
            clean = raw[:end]
            outer = json.loads(clean)
            inner = json.loads(outer['result'])
            snapshots = inner.get('snapshots', {})
            if snapshots:
                return snapshots
    return {}

# Usage
snapshots = fetch_options_with_fallback(["QQQ260717P00730000"], "2026-07-17")
```

### Key Findings
- MCP tools ARE available in cron sessions (contrary to earlier pitfall)
- REST API may return 401 while MCP works (different auth handling)
- Always try MCP first, then REST, then cached data
- Log the data source freshness in output