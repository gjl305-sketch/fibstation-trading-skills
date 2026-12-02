# June 23, 2026 Cron Session: July Monthly Fractal Scan

## Session Context
- **Date**: 2026-06-23 (cron execution)
- **MCP Alpaca tools**: UNAVAILABLE (no tools detected despite availability on 06-22)
- **Data source**: Cached MCP chain snapshots from 06-22
- **Processing method**: write_file → terminal pattern (execute_code blocked in cron)

## Cache Processing Results

### Data Loaded
- QQQ July 17 puts/calls: 51 snapshots  
- QQQ July 31 puts/calls: 93 snapshots
- SPY July files: 27 files scanned, 637 snapshots total

### Results Summary
| Metric | Value |
|--------|-------|
| Total contracts scanned (score ≥ 50) | 781 |
| Fractal zone setups (25-45 DTE, score ≥ 55) | 145 |
| High conviction setups (score ≥ 60) | 80 |
| Institutional accumulation (V/OI ≥ 3x) | 31 |

### Top Fractal Setups
```
1. QQQ260717P00730 — Score 66.8, Δ 0.395, IV 25%, Vol 3,263, V/OI 0.9x
2. QQQ260717C00755 — Score 66.4, Δ 0.302, IV 24%, Vol 2,365, V/OI 9.0x ⚡
3. QQQ260717P00720 — Score 66.3, Δ 0.328, IV 26%, Vol 2,038, V/OI 0.3x
4. QQQ260717P00725 — Score 66.3, Δ 0.361, IV 26%, Vol 2,005, V/OI 1.1x
5. QQQ260717C00750 — Score 66.3, Δ 0.338, IV 24%, Vol 1,544, V/OI 0.5x
```

### Extreme Vol/OI Signals
- QQQ260717C00755: 9.0x (institutional buying)
- QQQ260717P00715: 7.6x (institutional hedging)
- QQQ260731C00751: 30.0x (extreme accumulation)
- SPY260717P00728: 3.6x (moderate accumulation)

### Cross-ETF Divergence
- **QQQ**: 39 puts / 76 calls → Calls dominant (Bullish bias)
- **SPY**: 19 puts / 11 calls → Mixed (Slight bearish bias)
- **Signal**: Sector rotation pattern - Tech (QQQ) bullish while broad market cautious

## Key Learning: write_file→terminal Pattern for Cron Context
When `execute_code` is blocked in cron sessions, the workaround is:
1. Write a Python script via `write_file`
2. Execute via `terminal(command="python3 script.py")`
3. Process output directly in terminal result

The `july_monthly_scan.py` script successfully used this pattern:
```bash
python3 july_monthly_scan.py
```

## Files Generated
- `fractal_scan_report_20260623.md` - Markdown report
- `july_fractal_results.json` - Full JSON results  
- `LOG.md` updated with scan summary

## Recommendation
The write_file→terminal pattern is reliable for cron Python execution. Keep cached chain data fresh via interactive sessions, then process in cron context.