# Premarket Alert Off-Hours Behavior

**Date:** 2026-06-23
**Session:** Sunday cron scan

## When the Script Runs Outside Trading Hours

The `premarket-alert.py` script uses strict time window checks:

```python
is_premarket = (4 <= h < 9) or (h == 9 and m < 30)
is_early_market = (h == 9 and m >= 30) or (h == 10)
```

**Behavior:**
- Hours 4-9 AM ET (premarket) → Active scanning
- Hours 9:30-10 AM ET (early market) → Active scanning  
- All other hours → Silent exit (returns `None`, status `NOT_IN_WINDOW`)

## Current Session Findings (ET Time: 11:29 AM)

At 11:29 AM ET, the script correctly returned no output. This is **intended behavior**, not a failure.

## Alternatives During Off-Hours

When outside the premarket window:

### Crypto Scanning (24/7)
- `cg-scanner.py` or `cg-quick-scan.py` → CoinGecko 1h gainers >3%
- `fast-crypto-scanner.py` → MACD confirmation with volume filter
- Returns live crypto opportunities even during stock market off-hours

### Small-Cap Breakout Scanner (market hours)
- `breakout-smallcaps.py` → TradingView scan for <$20, <$5B mcap
- Works during regular market hours (after-hours may have stale data)

### Options Scanning
- `cron_scan_score.py` → QQQ/SPY options with 7-factor scoring
- Uses cached Alpaca MCP data, independent of market hours

## Recommendation

For Sunday evening / pre-market of next session:
- Wait for the scheduled 4 AM ET cron trigger
- Or manually run `premarket-alert.py` during 4-10 AM window
- Crypto scanners remain active as they trade 24/7