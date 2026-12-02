# Cache Directory Processing Pattern for Cron Scans

**When to Use:** Running a 15-min scheduled QQQ/TQQQ/SQQQ scan in a cron context where MCP tools may be unavailable or return stale data.

## Workflow

```python
# 1. Write a Python script via write_file
#    Place in C:\Users\germi\AppData\Local\hermes\scripts\
#    Script should:
#    - Read cached chain data from the Hermes cache directory
#    - Parse double-encoded JSON in result field
#    - Apply 7-factor scoring model
#    - Output text + voice summary

# 2. Execute via terminal
#    terminal(command="python3 script_name.py")

# 3. Parse output for delivery
#    - Text sent to Telegram
#    - Voice file generated via text_to_speech
```

## Cache File Locations

- `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\scan_results_0619.json`
- `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\sunday-postmarket-scan-2026-06-08.json`

## Double-Encoded JSON Handling

Cache files from MCP tools have this structure:
```json
{
  "result": "{\"next_page_token\":null,\"snapshots\":{...}}",
  "structuredContent": {...}
}
```

Parse with:
```python
import json

def load_cached_chain(path):
    raw = open(path, 'r').read()
    # Strip read_file line-number prefix if present
    if raw[0] != '{':
        idx = raw.find('{')
        if idx >= 0: raw = raw[idx:]
    
    outer = json.loads(raw)
    if 'result' in outer and outer['result']:
        inner = json.loads(outer['result'])
        return inner.get('snapshots', {})
    return {}
```

## OCC Symbol Parsing (18 chars)

```python
import re

def parse_symbol(sym):
    m = re.match(r'([A-Z]+)(\d{6})([CP])(\d{8})', sym)
    if not m: return None
    ul, exp_str, typ, strike_str = m.groups()
    strike = int(strike_str) / 1000  # e.g., QQQ260622P00730 → 730.0
    return ul, exp_str, 'Call' if typ == 'C' else 'Put', strike
```

## Session Findings

**2026-06-22:** Successfully processed `scan_results_0619.json` to generate:
- 14 high conviction setups (score ≥ 62)
- 2 institutional flow signals (Vol/OI > 25x)
- Fibonacci zone analysis: $725-728 put cluster on QQQ
- Voice summary for Telegram delivery