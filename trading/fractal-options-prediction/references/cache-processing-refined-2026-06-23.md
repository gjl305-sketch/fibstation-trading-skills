# Cache Processing Pattern Refined (2026-06-23)

## Problem
The cached MCP output in `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\call_*.txt` has a **triple-nested** JSON structure that the previous parser didn't fully handle.

## Structure
```json
{
  "result": "{\"_alpaca_mcp_security\":{...},\"data\":{\"next_page_token\":null,\"snapshots\":{...}}}",
  "structuredContent": {...}
}
```

Three layers:
1. **Layer 1**: File wrapper with `result` (string) and `structuredContent` (object)
2. **Layer 2**: MCP result wrapper — parsed from `result` string, contains `_alpaca_mcp_security` and `data`
3. **Layer 3**: Actual response data — inside `data`, contains `next_page_token` and `snapshots`

## Correct Parser
```python
import json

def load_chain_cache(filepath):
    """Load cached chain data from MCP output file (triple-encoded JSON)."""
    with open(filepath, 'r') as f:
        raw = f.read()
    
    # Layer 1: Parse file wrapper
    outer = json.loads(raw)
    
    # Layer 2: Parse MCP result string
    if 'result' in outer:
        inner = json.loads(outer['result'])
        
        # Layer 3: Extract actual data
        if 'data' in inner:
            return inner['data'].get('snapshots', {})
    
    return {}
```

## Previous Bug
The prior implementation (in `templates/process_cached_chains.py` and `scripts/cron_fractal_scan.py`) only handled double-encoding and stopped at the `inner` level, missing the `data` key. This resulted in **zero contracts loaded** even though the cache file contained 162+ contracts.

## Validation
- 2026-06-23 cron session: Fixed parser loaded 162 QQQ contracts and 142 SPY contracts
- Produced valid fractal setups: QQQ 695P (65.4), QQQ 748C (64.0), SPY 720P (64.0)
- Detected extreme vol/OI: QQQ 748C 102.9×, QQQ 723C 138.4×

## Files Updated
- `scripts/scan_options_cron.py` — uses corrected `load_chain_cache()`
- `templates/process_cached_chains.py` — template updated
- This reference documents the pattern for future sessions