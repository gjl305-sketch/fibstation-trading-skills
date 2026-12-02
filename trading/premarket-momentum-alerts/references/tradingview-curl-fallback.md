# TradingView Scanner Curl Fallback

When `premarket-alert.py` hangs on `urllib.request.urlopen` (30s timeout in cron), curl often succeeds immediately. This occurred on 2026-06-22 during premarket scanning.

## Problem
Python's `urllib.request.urlopen` in the premarket script timed out after 30s, returning empty results.

## Solution
Use curl directly with shorter, more reliable timeout:

```bash
curl -s -m 20 -X POST "https://scanner.tradingview.com/america/scan" \
  -H "Content-Type: application/json" \
  -d '{"symbols":{"tickers":[],"query":{"types":[]}},"columns":["name","close","change","market_cap_basic","volume","float_shares_outstanding","relative_volume_10d_calc"],"sort":{"sortBy":"change","sortOrder":"desc"},"range":[0,20]}'
```

## Minimal Working Payload
```json
{
  "symbols": {"tickers": [], "query": {"types": []}},
  "columns": ["name", "close", "change", "volume", "float_shares_outstanding", "relative_volume_10d_calc"],
  "sort": {"sortBy": "change", "sortOrder": "desc"},
  "range": [0, 20]
}
```

## Processing
Parse JSON response with standard jq or pipe to Python. Curl returns immediately with ~500 chars of data, while Python urllib can hang.