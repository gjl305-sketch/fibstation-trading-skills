# Alpaca Options Snapshots API — Pagination Quirk

## Problem

The Alpaca options snapshots endpoint (`/v1beta1/options/snapshots/{underlying}`) returns only the **nearest expiries** by default with `limit=200`. For QQQ on 2026-06-13, `limit=200` returned only 3 expiries (DTE 2-4) — all too near-term for most strategies.

## Solution: Paginate with page_token

The endpoint supports pagination via `next_page_token`. With `limit=1000` and 3-5 pages, you can reach expiries 2-4 weeks out:

```
Page 1: DTE 2-4 (404-434 contracts each)
Page 2: DTE 5-13 (300-742 contracts each)
Page 3: DTE 17-34 (350-742 contracts each)
```

## Implementation

```python
def fetch_all_snapshots(underlying, max_pages=5):
    all_snaps = {}
    url = f"{ALPACA_DATA}/v1beta1/options/snapshots/{underlying}?feed=indicative&limit=1000"
    for _ in range(max_pages):
        data = api_get(url)
        if "error" in data:
            break
        all_snaps.update(data.get("snapshots", {}))
        token = data.get("next_page_token")
        if not token:
            break
        url = f"{ALPACA_DATA}/v1beta1/options/snapshots/{underlying}?feed=indicative&limit=1000&page_token={token}"
    return all_snaps
```

## Underlying Price

The `v2/stocks/snapshots` and `v2/stocks/bars/latest` endpoints return 403 on paper accounts. Use:
1. `v2/stocks/trades/latest` — works on paper for some symbols
2. Yahoo Finance fallback — `https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=1d`

## Feed Types

- `indicative` — free, delayed quotes (sufficient for scanning)
- `opra` — requires subscription, real-time

Use `feed=indicative` for free-tier scanning.
