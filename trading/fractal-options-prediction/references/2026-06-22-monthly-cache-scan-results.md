# July Monthly Fractal Scan Results — 2026-06-22

## Session Summary
Processed cached MCP chain data for QQQ/SPY July monthly expiries (July 17 and July 31) using the write_file→terminal pattern (execute_code blocked in cron context).

## Technical Implementation Notes

### Working Pattern for Cache Processing (Cron-Safe)
```python
import json, re
from pathlib import Path

def load_chain_cache(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    # Strip read_file line-number prefix if present
    if content[0] != '{':
        idx = content.find('{')
        content = content[idx:] if idx >= 0 else '{}'
    # Find end of first complete JSON object
    depth = 0
    end = 0
    for i, ch in enumerate(content):
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0: end = i + 1; break
    clean = content[:end]
    outer = json.loads(clean)
    inner = json.loads(outer.get('result', '{}'))
    return inner.get('snapshots', {})

# Find SPY July files dynamically
CACHE_DIR = Path(r"C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results")
spy_july_files = []
for f in CACHE_DIR.iterdir():
    if f.name.startswith('call_') and f.name.endswith('.txt'):
        try:
            content = f.read_text(encoding='utf-8', errors='ignore')
            if 'SPY2607' in content and ('17' in content or '24' in content or '31' in content):
                spy_july_files.append(f)
        except:
            pass
```

### Cross-ETF Divergence Calculation
```python
# Filter for 25-45 DTE (true fractal zone)
fractal = [(s, d) for s, d in results if 25 <= d['dte'] <= 45 and s >= 55]

# Count puts vs calls per ETF
qqq_puts = sum(1 for s, d in fractal if d['ul'] == 'QQQ' and d['typ'] == 'put')
qqq_calls = sum(1 for s, d in fractal if d['ul'] == 'QQQ' and d['typ'] == 'call')
spy_puts = sum(1 for s, d in fractal if d['ul'] == 'SPY' and d['typ'] == 'put')
spy_calls = sum(1 for s, d in fractal if d['ul'] == 'SPY' and d['typ'] == 'call')

div_signal = "none"
if qqq_puts > qqq_calls and spy_puts > spy_calls:
    div_signal = "CONSENSUS BEARISH"
elif qqq_calls > qqq_puts and spy_calls > spy_calls:
    div_signal = "CONSENSUS BULLISH"
elif qqq_puts > qqq_calls:
    div_signal = "QQQ-HEAVY BEARISH (watch for tech weakness)"
```

## Results

### Files Processed
- July 17 snapshots: 51 contracts (QQQ-focused)
- July 31 snapshots: 93 contracts (QQQ + SPY)
- SPY July cache files found: 27 files
- SPY July total snapshots: 637

### Fractal Setups Identified: 145 contracts (25-45 DTE, score ≥55)

| Symbol | Type | Strike | DTE | Score | IV | Volume | V/OI | Δ |
|--------|------|--------|-----|-------|-----|--------|------|----|
| QQQ260717P00730 | Put | $730 | 25 | 66.8 | 25% | 3,263 | 0.9x | 0.395 |
| QQQ260717C00755 | Call | $755 | 25 | 66.4 | 24% | 2,365 | 9.0x | 0.302 |
| QQQ260717P00720 | Put | $720 | 25 | 66.3 | 26% | 2,038 | 0.3x | 0.328 |
| QQQ260731C00753 | Call | $753 | 39 | 64.4 | 24% | 56 | 2.8x | 0.356 |
| SPY260717P00730 | Put | $730 | 25 | 64.0 | 16% | 4,247 | 0.7x | 0.277 |

### Institutional Accumulation (V/OI ≥ 3x, Fractal Zone): 31 contracts

Notable signals:
- QQQ260731C00751: 30.0x vol/OI (extreme accumulation on July 31 calls)
- SPY260717P00728: 3.6x vol/OI (institutional put buying)

### Cross-ETF Divergence
- QQQ: 76 calls / 39 puts → **Calls Dominant** (bullish tech bias)
- SPY: 19 puts / 11 calls → **Puts Dominant** (cautious market)
- **Signal: Mixed/None** — sector rotation pattern observed

## Actionable Insights

1. **QQQ July 31 calls** (39 DTE) showing strongest institutional accumulation — tech rally continuation thesis
2. **QQQ July 17 puts** (25 DTE) with extreme volume — intraday dip protection
3. **Cross-ETF split** suggests tech outperforming broad market — favor QQQ long calls over SPY
4. **IV in optimal range** (16-27%) for long directional plays
5. **Delta in sweet spot** (0.30-0.40) across top setups

## Files Referenced
- `scripts/july_monthly_scan.py` — working scanner for cached data
- `scripts/july_fractal_results.json` — full JSON output
- `scripts/fractal_scan_report_20260622.md` — formatted report