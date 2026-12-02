# TradingView Live Pre-Market Scanner Pattern

## The Problem: Stale Alpaca Snapshots

During pre-market hours (4AM–9:30AM ET) and extended hours (4PM–8PM ET), Alpaca's
`get_stock_snapshot()` and `get_stock_latest_trade()` return **stale data from the
prior regular-session close** when using the default IEX/NBBO feed. The
`latestQuote.timestamp` shows yesterday's EOD, not current prices.

This led to the user correcting me: "those are fridays number" — I showed old
Friday data when Monday's pre-market was already live.

## The Fix: TradingView Scanner API with `premarket_change` Column

Instead of relying on Alpaca snapshots (which require feed=delayed_sip, have
column-index fragility, and often miss small-cap stocks), hit TradingView's
scanner API directly with the `premarket_change` column.

### Endpoint
```
POST https://scanner.tradingview.com/america/scan
Content-Type: application/json
```

### Required Columns for Live Pre-Market
```json
{
  "columns": [
    "name",                          // d[0] — symbol
    "close",                         // d[1] — previous close
    "change",                        // d[2] — regular session change %
    "volume",                        // d[3] — current volume
    "relative_volume_10d_calc",      // d[4] — relative volume
    "market_cap_basic",              // d[5] — market cap
    "premarket_change",              // d[6] — LIVE pre-market change %
    "premarket_gap",                 // d[7] — pre-market gap from close
    "description"                    // d[8] — company name
  ]
}
```

### Filter for Pre-Market Stocks Only
```json
{
  "filter": [
    {"left": "premarket_change", "operation": "nempty"}
  ]
}
```

This returns ONLY stocks that have pre-market trade data — no stale data,
no stocks that haven't traded yet.

### Ross Cameron Filter
Apply after receiving the API response (not in the payload — TradingView filters
are limited):
```python
premkt_chg >= 30 and relvol >= 5 and vol >= 100000 and 0.50 <= price <= 200
```

### Cron Job Running This
The `gap-scanner.py` and `live-ross-scan.py` both use this approach. The key
difference: `gap-scanner.py` uses trading session-relative gap columns while
`live-ross-scan.py` uses the `premarket_change` column specifically.

### Verification
```bash
# Quick live check
python /c/Users/germi/AppData/Local/hermes/scripts/live-ross-scan.py
```
Expected: top movers with live pre-market % changes, NOT yesterday's close data.

## Comparison: Alpaca MCP vs TradingView API

| Aspect | Alpaca MCP Snapshots | TradingView Scanner API |
|--------|---------------------|------------------------|
| Pre-market prices | ❌ Stale close until 9:30AM | ✅ Live pre-market trades |
| Small caps | ❌ No bar data for micro-caps | ✅ Everything that trades |
| Column stability | ✅ Fixed fields | ⚠️ Column index fragility |
| Rate limit | ~100 req/min (MCP) | ~2 req/sec |
| Ross filter | Manual post-process | Built into script |

## Key Column Index Warning

TradingView's scanner returns arrays (`d`), not dicts. If you add or reorder
columns in the payload, ALL `vals[N]` references in the parsing code must
update. This is the #1 source of bugs when modifying scanner scripts.

**Preferred pattern**: Define a named constant for each column index at the top
of the script:
```python
IDX_SYMBOL = 0
IDX_PREMKT_CHG = 6
IDX_RELVOL = 4
IDX_VOLUME = 3
```
Then use `vals[IDX_SYMBOL]` instead of `vals[0]`. Adding a column only requires
inserting one new constant instead of auditing every `vals[N]` reference.

## Session Context

Created: 2026-06-29
Trigger: User corrected me — "those are fridays number" — Alpaca snapshots
were returning stale Friday close data during Monday pre-market.
Fix: Created `scripts/live-ross-scan.py` and this reference.