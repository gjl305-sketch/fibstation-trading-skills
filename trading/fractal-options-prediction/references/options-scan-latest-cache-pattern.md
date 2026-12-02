# Pre-processed Cache Shortcut

When running options scans in cron context, the `options_scan_latest.json` file in the cache directory contains pre-processed results that bypass individual file processing.

## File Location
`~/AppData/Local/hermes/cache/terminal/hermes-results/options_scan_latest.json`

## Structure
```json
{
  "timestamp": "2026-06-22T15:24:49",
  "qqq_price": 740.48,
  "spy_price": 748.46,
  "total_scanned": 513,
  "fractal_picks": [...],
  "high_conviction": [...],
  "extreme_vol_oi": [...]
}
```

## Usage in Cron Scripts
```python
import json
with open('~/AppData/Local/hermes/cache/terminal/hermes-results/options_scan_latest.json') as f:
    data = json.load(f)
fractal_setups = data.get('fractal_picks', [])
high_conviction = data.get('high_conviction', [])
extreme_vol = data.get('extreme_vol_oi', [])
```

This is faster than processing 81 individual chain files and gives same results.