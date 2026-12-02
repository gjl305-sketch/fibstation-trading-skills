# CoinGecko Crypto Scanner

**Date:** 2026-06-23
**Purpose:** 24/7 crypto momentum scanning when stock market is closed or outside premarket window

## Scripts
- `cg-scanner.py` — Filters CoinGecko response for 1h gainers >3%
- `cg-quick-scan.py` — Standalone script that fetches + filters in one call
- `cg_scan.json` — Cached CoinGecko data (from CoinGecko API)

## When to Use It
- Outside stock market hours (weekends, evenings)
- When premarket-alert.py returns silent (correct behavior outside 4-10 AM ET)
- For 24/7 momentum scanning

## Sample Output (2026-06-23)
```
CoinGecko GAINERS >3%: 11
  WLD      $0.6382       1h:+3.0%  Vol:$442.8M
  NEAR     $2.1700       1h:+3.1%  Vol:$252.3M
  ENA      $0.0921       1h:+4.5%  Vol:$118.6M
  BTW      $0.0865       1h:+6.3%  Vol:$79.5M
  SYN      $0.1939       1h:+10.4%  Vol:$63.1M
```

## Key Finding
Only 1 gainer >3% in the current scan (BEAT at 3.5%). This is **quiet market action** — no substantial crypto momentum.

## Integration Notes
- CoinGecko scanner runs 24/7 (market hours don't affect it)
- When stock market is inactive, crypto scanners provide alternative opportunities
- Both can be used together for full coverage