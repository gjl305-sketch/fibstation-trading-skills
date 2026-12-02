# June 22 2026 Monthly Scan Summary (CACHE-DERIVED)

**Timestamp:** June 22, 2026 | **Data Source:** Cached scan_results_0619.json (market closed since then)

## Key Findings

### Market Context
- QQQ: $739.82 | SPY: $746.75
- Next market open: 2026-06-22 09:30 ET

### High Conviction Setups (Score ≥ 62)
| Symbol | Type | Strike | DTE | IV | Delta | Theta | Premium | Vol/OI | Score |
|--------|------|--------|-----|----|-------|-------|---------|--------|-------|
| QQQ260710P00725000 | Put | 725 | 21 | 26% | -0.347 | -0.374 | $10.83 | 23.9x | 64.9 |
| QQQ260710P00728000 | Put | 728 | 21 | 26% | -0.372 | -0.383 | $11.91 | 26.2x | 64.4 |
| SPY260717P00725000 | Put | 725 | 28 | 17% | -0.238 | -0.175 | $4.65 | **45.5x** | 64.0 |

### Institutional Flow Signals (Vol/OI > 25x)
- **SPY 725P (Jul 17):** 45.5x vol/OI with 22,046 volume — strongest institutional put activity
- **QQQ 728P (Jul 10):** 26.2x vol/OI with 2,257 volume — secondary put accumulation

### Fibonacci Zone Analysis
Put strike cluster concentrated around **$725-728** on QQQ, corresponding to:
- June 12 selloff low ($695) Fibonacci retracement levels
- 2-3% OTM zone from current QQQ price ($739.82)

## Voice Summary
"Found 14 high probability setups. QQQ put 725 strike at 26% IV. QQQ put 728 strike at 26% IV. SPY put 725 strike at 17% IV."

## Technical Notes
- Used cache-directory processing pattern (MCP tools may have API limitations in cron)
- Processed double-encoded JSON from scan_results_0619.json
- Applied 7-factor scoring model to 788 candidate contracts
- Identified 14 actionable setups, 2 with institutional-level vol/OI