# Live Pre-Market Scanner — TradingView API

## Why This Exists

Alpaca's `get_stock_snapshot` and `get_stock_bars` return **stale Friday close data** during pre-market hours (4AM-9:30AM ET). They do NOT show live pre-market prices. The user explicitly corrected this: *"those are fridays number"* and demanded *"use any tool service or skill"* for live data.

**TradingView's scanner API is the correct live source for pre-market data.**

## The Technique

Hit `https://scanner.tradingview.com/america/scan` with a POST request containing the `premarket_change` column. This returns live pre-market % changes for stocks that are trading in pre-market.

### Key Columns

| Index | Column | Purpose |
|-------|--------|---------|
| d[0] | `name` | Stock symbol |
| d[1] | `close` | Previous close price |
| d[2] | `change` | Regular session % change |
| d[3] | `volume` | Total volume |
| d[4] | `relative_volume_10d_calc` | Volume vs 10-day average |
| d[5] | `market_cap_basic` | Market cap (may be None for some tickers) |
| d[6] | **`premarket_change`** | **LIVE pre-market % change — the primary signal** |
| d[7] | `description` | Company name |

### Ross Cameron Filter

```python
good = (premarket_change >= 30                        # gap >= 30%
        and relative_volume_10d_calc >= 5              # volume >= 5x average
        and volume >= 100000                            # at least 100K shares
        and 0.50 <= close <= 200                       # price range
        and close is not None)
```

### Full Payload

```json
{
  "columns": ["name","close","change","volume","relative_volume_10d_calc",
              "market_cap_basic","premarket_change","description"],
  "filter": [{"left":"premarket_change","operation":"nempty"}],
  "ignore_unknown_fields": false,
  "options": {"lang":"en"},
  "range": [0, 30],
  "sort": {"sortBy":"premarket_change","sortOrder":"desc"},
  "symbols": {"query":{"types":[]},"tickers":[]}
}
```

### When This Data is Meaningful

| Time Window | Data Quality | Notes |
|-------------|-------------|-------|
| 4AM-6AM ET | Thin | Early pre-market, few stocks moving |
| 6AM-9AM ET | Good | Most pre-market volume happens here |
| 9AM-9:30AM ET | Best | Peak pre-market, best signal for open |
| 9:30AM ET+ | Switch to regular % change | Market opens |

During very early pre-market (4-6AM), many stocks show large % changes on tiny volume. Apply the relvol >= 5x filter aggressively during this window.

## On-Demand Script

**File:** `scripts/live-ross-scan.py`

Run anytime for fresh data:
```bash
python scripts/live-ross-scan.py
```

### What it does
1. Fetches top 25 pre-market movers from TradingView
2. Applies the Ross filter (30% gap, 5x vol, 100K vol, $0.50-$200)
3. Highlights qualifying setups with 🔥 marker
4. Shows market session info

### Stdlib Only
The script uses only `json`, `urllib.request`, `sys`, and `datetime` — no pip dependencies.

## Real Example: Monday June 29, 2026

Output at 8:33 AM ET:
```
LIVE ROSS SCAN — Monday 08:33 AM ET
  #  Symbol    Premkt%   Close$     Volume     RelVol  Name
   1      UPC   397.3%    $2.96  18,515,256   33.8x  Universe Pharmaceuticals Inc  🔥ROSS
```

Only one Ross-qualified setup (UPC). Note: the premarket_change increased from +343% to +397% in under 2 minutes of real time — this demonstrates the data is genuinely live, not cached.

## Pitfalls

- **TradingView API rate limits**: ~2 req/sec. The scanner handles this via the shared `scanner_utils.py` retry logic.
- **No premarket data for all stocks**: Many stocks have zero pre-market trades and won't appear in results. This is normal.
- **Column index fragility**: If you add columns to the payload, update ALL `d[N]` references in the parser. The column indices change when you reorder.
- **Market cap can be None**: Always guard against None in MCap field.
- **Time zone display**: `datetime.astimezone()` on Windows may show wrong timezone (system TZ, not ET). Manually compute ET or accept the display offset.
