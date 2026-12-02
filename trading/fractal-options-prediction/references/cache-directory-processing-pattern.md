# Cache Directory Processing Pattern (For Cron Scans)

## When to Use
When MCP tool results are too large for the chat context window (saved as `.txt` in the cache directory) AND `execute_code` is blocked (cron sessions). Use the `write_file` → `terminal` approach instead.

## Cache Directory
```
C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\
```
Files are named `call_<id>.txt` — the `read_file` tool returns them with line-number prefixes.

## The Pattern (Validated 2026-06-15)

### Step 1: Make MCP calls to fetch large data
MCP tools like `mcp_alpaca_get_option_chain` return results that may exceed context limits. When they do, Hermes persists them to the cache directory automatically.

### Step 2: Read the file path from the tool output
The MCP tool output contains:
```
This tool result was too large (X characters, Y KB).
Full output saved to: C:/Users/germi/AppData/Local/hermes/cache/terminal/hermes-results/call_<id>.txt
```

### Step 3: Write a Python script to read and process the cached files
```python
import json
from pathlib import Path

CACHE = Path(r"C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results")
FILES = [
    "call_00_<id>.txt",  # Use the actual filenames from tool output
    "call_01_<id>.txt",
]

all_snapshots = {}

for fname in FILES:
    fpath = CACHE / fname
    if not fpath.exists():
        continue
    raw = fpath.read_text(encoding='utf-8')
    
    # CRITICAL: read_file output includes line-number prefixes like "1|{..."
    # Strip everything before the first '{'
    if raw[0] != '{':
        idx = raw.find('{')
        if idx < 0:
            continue
        raw = raw[idx:]
    
    # Parse double-encoded JSON from Alpaca chain
    try:
        outer = json.loads(raw)
    except json.JSONDecodeError:
        continue
    
    result_raw = outer.get('result')
    if not result_raw:
        continue
    
    try:
        inner = json.loads(result_raw)
    except json.JSONDecodeError:
        inner = result_raw
    
    snapshots = inner.get('snapshots', {})
    
    # CRITICAL: Inject symbol field if missing (Alpaca REST quirk)
    for sym, data in snapshots.items():
        if 'symbol' not in data:
            data['symbol'] = sym
        all_snapshots[sym] = data
```

### Step 4: Run via terminal (not execute_code)
```bash
cd /c/Users/germi && python3 path/to/script.py
```
Use `python3` explicitly (not just `python`) on git-bash/MSYS2.

### Step 5: Read output from terminal result
The terminal output is returned as-is (no line-number prefixes). Parse with json.loads or grep as needed.

## Key Pitfalls

### 1. Line-Number Prefixes Break JSON
`read_file` returns lines like `1|{"result": "..."}` and `total_lines: 0` at the end. The leading `1|` is NOT valid JSON. Always strip it:
```python
if raw[0] != '{':
    idx = raw.find('{')
    raw = raw[idx:]
```

### 2. File Path Changes Between Sessions
Cache filenames are auto-generated per-call and vary between sessions. Always get the paths from the MCP tool output — never hardcode them.

### 3. Double-Encoded JSON
Alpaca MCP returns `{"result": "{\"snapshots\":{...}}"}` — the `result` field is a JSON string that must be parsed twice.

### 4. Multiple Pages
If the initial chain call returns a `next_page_token`, make a second MCP call to get the remaining data. Save to a second cache file and merge in Python.

### 5. Symbol Field Not Always Present
Alpaca REST `/v1beta1/options/snapshots` returns snapshot objects keyed by OCC symbol but WITHOUT a `symbol` field inside each snapshot. Always inject it before scoring (see step 3 above).

## Comparison with REST API Fallback
The cache-directory approach works when MCP tools ARE available but return too much data. When MCP tools are completely unavailable (some cron sessions), use the REST API fallback documented in `references/alpaca-options-cron-api-limitation-2026-06-09.md`.