# After-Hours → Premarket Watchlist Workflow

**Trigger:** 8:00-10:00 PM ET daily scan of top gainers after extended-hours session ends.

## Purpose
Capture the day's biggest % gainers that ran during regular + extended hours, verify catalysts, and queue them for next-day premarket scanning (4AM ET). This prevents overnight FOMO entries on thin BOATS liquidity while ensuring no momentum plays are missed.

## Workflow (validated 2026-06-29)

### Step 1: Broad Scan
```
POST https://scanner.tradingview.com/america/scan
```
- **Columns:** `name`, `close`, `change`, `volume`, `relative_volume_10d_calc`, `market_cap_basic`, `description`
- **Filter:** change ≥ +5%, volume ≥ 100K, price ≥ $0.20, exchange ∈ [AMEX, NASDAQ, NYSE]
- **Range:** top 30 by % change descending

### Step 2: Identify Top Runners
Focus on stocks meeting aggressive momentum criteria:
- **Gap ≥ +30%** from previous close (verified via Alpaca snapshot `prevDailyBar.c` vs `dailyBar.c`)
- **Rel vol ≥ 5x** (higher is better — 20x+ = institutional interest)
- **Volume ≥ 1M shares** (liquidity filter for tight spreads)
- **Price:** $0.50-$200 (penny stocks welcome if volume validates)

### Step 3: Verify Catalysts
Check Alpaca news API for each top-5 candidate:
```
mcp_alpaca_get_news(symbols="UPC,TNMG,DCOY,...", sort="desc", limit=15)
```
- Look for: earnings, contract awards, FDA news, private placements, crowdfunding records
- Note the catalyst type and whether it's a one-time pop or has continuation potential
- Benzinga/sector-based roundups are the most informative source

### Step 4: Check After-Hours Price Action (BOATS prints)
Query Alpaca snapshots for each top-5 symbol:
```
mcp_alpaca_get_stock_snapshot(symbols="...", feed="iex")
```
Key fields:
- `latestTrade.p` + `latestTrade.t` — last trade price and time (can be 8:30-9:00 PM ET)
- `latestQuote.bp` / `ap` — overnight bid/ask (wide spreads expected)
- `minuteBar` — last executed bar in after-hours/BOATS
- `dailyBar.h` / `dailyBar.l` — today's range (identifies if stock faded from highs)

**Exchange code "V" = IEX/after-hours.** Trades on V at 8:53 PM, 8:57 PM, 8:58 PM are real after-hours prints, not artifacts. Treat as after-hours residue, not actionable entry price.

### Step 5: Queue for Premarket
Log the full scan to `decision_log.jsonl` with action `eod_scan`:
```json
{
  "ts": "2026-06-29T21:43:00-04:00",
  "scan_id": "afterhours-20260629-2143",
  "action": "eod_scan",
  "session": "overnight",
  "data": {
    "top_5": [
      {"symbol": "UPC", "price": 12.18, "gap_pct": 333.0, "rel_vol": 23.0, "volume": 55000000, "catalyst": "pharma spike", "mcap": 1900000, "after_hours_last": "11.96@20:57"}
    ],
    "notable_extras": ["NNBR +31.2% $3.62 187x relvol — NVIDIA contract"]
  }
}
```

### Step 6: Build the Watchlist Report
Produce a ranked report for delivery. Format:

```
🏆 TOP 5 AFTER-HOURS RUNNERS (QUEUED FOR TUESDAY PREMARKET)

🥇 **UPC** — Universe Pharmaceuticals (+333%, $12.18)
- Prev close: $2.81 | Volume: 55M | Rel Vol: 23x
- Catalyst: Health care sector mover, gap +160% premarket
- Last after-hours: $11.96 @ 8:57 PM
- ⚡ Watch: Open gap continuation or profit-taking fade at 4AM
```

Include notable extras with lower gains but exceptional volume/rel vol.

## BOATS/Night Session Edge Cases

| Observation | Implication |
|-------------|-------------|
| **Trades print past 8PM** on exchange V | Late BOATS prints are real but thin — one 100-share trade can move price 5% |
| **Alpaca quotes at 8:59 PM** for ultra-micro caps | The "after-hours ends at 8PM" boundary is a policy rule, not a technical one |
| **Bid/ask spread widens massively** after 8PM | 5-15% spread is normal for micro-caps overnight |
| **Same stock can show different prices** on TV vs Alpaca snapshot | TV shows day's final/current; Alpaca snap has precise last trade timestamp |

## Known Pitfalls
- **Don't chase overnight:** A stock that closed at $12.18 may open Tuesday at $8.00. The overnight price from BOATS is not a reliable entry signal.
- **Catalyst freshness:** A morning news catalyst at 9 AM ET is stale by 9 PM. Check if there's new after-hours news before queuing.
- **Volume discrepancy:** TV shows 55M shares for UPC but Alpaca snapshot shows 263K. Two different data sources — TV aggregates all venues, Alpaca shows its feed only.
- **Gap % from prev close vs intraday high:** DCOY closed at $9.59 but hit $13.51 intraday. The +63% gap is from prev close ($5.89); the fade from $13.51 high means potential gap-down risk next day.
