# Cache Directory Processing Pattern - Refined (June 22, 2026)

## Issue Discovered
When processing cached MCP chain files in a cron context, the `score_contract` function needs to receive `strike` explicitly because it calculates OTM distance. The original pattern had the function receiving `dte` but not `strike`, causing incorrect OTM scoring.

## Working Pattern (write_file → terminal)

### Step 1: Write the processing script
```python
#!/usr/bin/env python3
import json, math, os
from datetime import date

TODAY = date(2026, 6, 22)  # Set to current date
CACHE_DIR = os.path.expanduser("~/hermes/profiles/cloudforge/cache/terminal/hermes-results")

def parse_chain_file(filepath):
    with open(filepath, 'r') as f:
        raw = f.read()
    if raw[0] != '{':  # Strip read_file prefix
        idx = raw.find('{')
        raw = raw[idx:] if idx >= 0 else '{}'
    outer = json.loads(raw)
    inner = json.loads(outer.get('result', '{}'))
    return inner.get('snapshots', {})

def parse_oc_symbol(sym):
    c = sym.split('_')[0]
    if len(c) < 18:
        return None, None, None, None
    ul = c[:3]
    try:
        exp = datetime.strptime(c[3:9], '%y%m%d').date()
    except:
        return None, None, None, None
    typ = 'call' if c[9] == 'C' else 'put'
    strike = int(c[10:]) / 1000.0
    return ul, exp, typ, strike

def score_contract(data, ul_price, dte, strike):  # PASS STRIKE HERE
    greeks = data.get('greeks', {})
    iv = data.get('impliedVolatility', 0) or 0
    delta = abs(greeks.get('delta', 0))
    ...
    otm_pct = abs(strike - ul_price) / ul_price * 100  # requires strike
    otm_score = 10 if 0.5 <= otm_pct <= 3.0 else 5 ...
    return total_score, breakdown, vol_oi
```

### Step 2: Run via terminal
```bash
python your_cache_processor.py
```

### Step 3: Output structured JSON for voice delivery
```python
voice_text = f"Options alert! {ul} {strike}{typ[0].upper()} for {exp} expiring in {dte} days is scoring {score} out of 70. Delta is {delta:.3f}, implied volatility is {iv:.1%}. Consider this as a potential trade."
print(f"VOICE_TEXT: {voice_text}")
```

## Key Parameter Passes
- `score_contract(data, ul_price, dte, strike)` — strike is REQUIRED for OTM scoring
- After calling score_contract, format with `round(score, 1)` for clean output
- Store vol_oi ratio for extreme activity detection (threshold: ≥3.0 for signal, ≥30.0 for unusual)

## Output Structure
Save results as JSON with both fractal setups (30-45 DTE) and high conviction (>=60) categories for flexible downstream consumption.

See `scripts/options_scan_today.py` for working implementation.