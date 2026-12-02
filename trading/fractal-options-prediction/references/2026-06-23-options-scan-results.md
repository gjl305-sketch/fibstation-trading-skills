# June 23, 2026 Options Scan - Cache Processing Validation

## Summary
Successfully processed **3,239 July expiry contracts** from cached MCP data using the write_file→terminal pattern. SPY dominated fractal setups with 90 puts vs QQQ's 65 puts, resulting in a **CONSENSUS BEARISH** signal.

## Key Findings

### Fractal Setups (25-45 DTE, score ≥ 55)
- **Total qualified**: 169 contracts
- **High conviction (≥60)**: 69 contracts
- **Institutional accumulation (V/OI ≥ 3x)**: 56 contracts

### Top 5 High Conviction Picks

| Rank | Contract | DTE | Score | IV | Volume | Vol/OI | Delta |
|------|----------|-----|-------|-----|--------|--------|-------|
| 1 | SPY 730P (Jul 31) | 38 | **70** | 21% | 8,340 | 20.0x | 0.313 |
| 2 | SPY 735P (Jul 31) | 38 | **67** | 21% | 579 | 1.2x | 0.345 |
| 3 | SPY 740P (Jul 31) | 38 | **67** | 21% | 403 | 1.0x | 0.380 |
| 4 | SPY 740P (Jul 24) | 31 | **66** | 21% | 247 | 1.2x | 0.376 |
| 5 | SPY 735P (Jul 24) | 31 | **66** | 21% | 217 | 0.3x | 0.341 |

### Cross-ETF Divergence
- **QQQ**: 65 puts / 12 calls in fractal zone
- **SPY**: 90 puts / 2 calls in fractal zone
- **Signal**: CONSENSUS BEARISH — broad market downside bias

## Validation Notes

1. **Cache processing pattern works**: Multiple July cache files were merged by scanning for `QQQ2607`/`SPY2607` patterns in cached files
2. **SPY stronger institutional signal**: SPY July 31 730P showed 20x vol/OI with 8,340 contracts — cleanest play with low IV (21%)
3. **Voice delivery successful**: Generated audio alert via `text_to_speech` for top pick
4. **No QQQ calls in top setups**: Despite QQQ having some call setups, SPY puts dominated by volume and quality

## Script Used
`june23_options_scan.py` — merged the `scan_long_dte.py` pattern with cache aggregation for July monthly expiries

## Actionable Takeaway
The July 31 730P (SPY) at score 70 with 20x vol/OI represents institutional positioning for ~3% downside by month-end. SPY's lower IV and tighter spreads make it the cleaner play vs QQQ for this setup.