---
name: trading-data-validation
version: 1.0.0
description: Cross-validate trading data against 2+ sources.
tags: [trading, data-quality, validation, architecture]
curator_managed: true
---

# Trading Data Validation Pattern

**Core Requirement**: Every trading agent MUST cross-reference data against at least 2 sources:
1. **Historical baseline** - Last trading day's data from a historical endpoint
2. **Live source(s)** - Current real-time or near-real-time data

This pattern prevents trading on stale, delayed, or single-source data.

## Architecture

### Data Flow
```
scan_top_gainers() or get_batch_prices()
  ├─> Fetch from primary source (Moomoo/TradingView)
  ├─> _get_historical_baseline(symbols)
  │     ├─> yfinance (primary): 5-day history, take last trading day
  │     └─> Alpha Vantage TIME_SERIES_DAILY (fallback)
  └─> _cross_validate_with_historical(live_data, historical_baseline, live_sources)
        ├─> Calculate gap_pct = ((current - prev_close) / prev_close) * 100
        ├─> Calculate vs_yesterday (same as gap_pct)
        ├─> Log price discrepancies if cross-sources differ by >2%
        └─> Enrich each record with historical metadata
```

### Required Metadata Fields

Every validated record MUST include:

| Field | Type | Description |
|-------|------|-------------|
| `prev_close` | float | Last trading day's close price |
| `gap_pct` | float | Gap % from previous close |
| `vs_yesterday` | float | Performance vs yesterday (%) |
| `historical_source` | str | Source of historical data (yfinance/alphavantage) |
| `cross_sources` | list[str] | Live sources checked (alphavantage/google_finance/etc) |

### Data Sources (Priority Order)

**Historical Baseline:**
1. `yfinance` - Most reliable for historical closes
2. `Alpha Vantage TIME_SERIES_DAILY` - Fallback

**Live Sources:**
1. `Moomoo OpenD API` - Real-time snapshots (pre-market, after-hours, regular)
2. `Alpaca Live Data API` - Real-time trades (requires live keys)
3. `Finnhub` - Real-time quotes
4. `Alpha Vantage GLOBAL_QUOTE` - Delayed quotes
5. `Google Finance` - Web scraping (fragile, use sparingly)
6. `X/Twitter` - Sentiment analysis (optional)

## Implementation Pattern

### Scanner Module (`scanner.py`)
```python
def scan_top_gainers(limit: int = 10) -> List[Dict[str, Any]]:
    # 1. Fetch from primary source (Moomoo based on session)
    if session == "pre_market":
        primary_results = _try_moomoo_pre_market()
    elif session == "regular":
        primary_results = _try_moomoo_regular()
    elif session == "after_hours":
        primary_results = _try_moomoo_after_hours()
    
    # 2. Cross-validate primary vs secondary (TradingView)
    validated = _cross_validate_gainers(primary_results, secondary_results, limit)
    
    # 3. NEW: Fetch historical baseline
    if validated:
        symbols = [v['symbol'] for v in validated]
        historical_baseline = _get_historical_baseline(symbols)
        live_sources = _get_live_sources(symbols)
        
        # 4. Cross-validate with historical data
        validated = _cross_validate_with_historical(
            validated,
            historical_baseline,
            live_sources
        )
    
    return validated
```

### Market Data Module (`market_data.py`)
```python
def get_batch_prices(symbols: list[str]) -> Dict[str, Dict[str, Any]]:
    # 1. Query all sources (Moomoo, Alpaca, Finnhub, Alpha Vantage, yfinance)
    # 2. Cross-validate live sources (prefer REALTIME, check price spread)
    # 3. NEW: Cross-validate with historical baseline
    if results:
        historical_baseline = _get_historical_baseline(list(results.keys()))
        results = _cross_validate_with_historical(results, historical_baseline)
    
    return results
```

### Daemon Integration (`premkt_daemon.py`, `rth_scalper.py`)

Log historical context in every entry decision:
```python
log_decision(self.scan_id, symbol, "entry_placed",
            f"Buy order placed: {qty}sh @ ${price:.2f} [{freshness}] "
            f"confidence={gainer.get('confidence','?')} "
            f"sources={gainer.get('sources_checked', [price_quote.source])} "
            f"gap={gainer.get('gap_pct', 0):.2f}% vs_yesterday={gainer.get('vs_yesterday', 0):.2f}% "
            f"(order: {order['id']})",
            data={
                "qty": qty,
                "price": price,
                "freshness": freshness,
                "order_id": order["id"],
                "confidence": gainer.get('confidence'),
                "sources_checked": gainer.get('sources_checked'),
                # Historical metadata
                "prev_close": gainer.get('prev_close'),
                "gap_pct": gainer.get('gap_pct'),
                "vs_yesterday": gainer.get('vs_yesterday'),
                "historical_source": gainer.get('historical_source'),
                "cross_sources": gainer.get('cross_sources')
            })
```

## Decision Criteria

### When to Trade
- **HIGH confidence**: Sources agree (<2% spread), gap > 20%, vs_yesterday > 20%
- **MEDIUM confidence**: Minor discrepancies (2-5% spread), gap > 15%
- **LOW confidence**: Major discrepancies (>5% spread), single source, gap < 10%

### Risk Signals
- **Gap too small** (<10%): Not enough momentum
- **Price disagreement** (>5%): Data quality issue
- **Stale historical data**: yfinance/Alpha Vantage failed
- **No cross-validation**: Only 1 source responded

## Universe Coverage (the screener must see the strategy's stocks)

A fresh, cross-validated packet built from the wrong universe produces correct-looking NO_TRADEs while the real runners trade without you. Validate coverage before freshness:
1. Query the live screener endpoint yourself and confirm known current runners appear in its top-N; a curated list (e.g. a predefined large-cap day-gainers screener) silently excludes low-float momentum names no matter how fresh it is.
2. Prefer a filtered scanner (change + volume floor + relative-volume column, sorted by change desc) over a predefined gainers list; keep the predefined list as fallback only.
3. Never treat screener daily change% as entry momentum — the volume/momentum gate must run on intraday bars. A stock can print +9% daily with flat intraday bars and correctly fail a 5x relative-volume gate.
4. Grep for callers before trusting any discovery/validation function — a well-coded source that is defined but never called contributes nothing, no matter its priority in comments.
5. Pass volume and relative-volume through every row-shaping step; a shaper that strips them silently forces every downstream gate to fail on missing data.
6. Fallback chains (try B only if A errors) mask universe gaps because the fallback succeeds with wrong data. Fallback preserves availability; only AND-validation across independent sources establishes coverage.

## Packet vs Broker Truth (prepared context is advisory)

When a prepared packet feeds a trading decision, validate it against broker truth before scoring performance:
1. Score P&L from broker fills/positions only (`/v2/positions`, `/v2/orders`, `/v2/account/activities/FILL`); treat packet account caches as advisory.
2. Check packet freshness per component (generation age vs TTL, account age vs account threshold, per-symbol bar age vs bar threshold); mark stale/unavailable symbols explicitly instead of treating them as flat.
3. Reconcile every non-dust position to one working sell-side stop/stop-limit, normalizing symbols (strip `/` and `-`, uppercase) and accepting only working statuses (`new`/`accepted`).
4. Separate dust leftovers from real exposure before declaring win/loss; re-read a surprising dust unrealized value before reporting it.
5. Explain zero-trade periods from session and gates (market closed, weekday-only crypto halt, loss-streak cooldown, `NO_TRADE` on missing price or low relative volume) before declaring an outage.
6. Treat transport `connected` with zero received events/snapshots as a push/cycle gap, and empty cycle/fill ledgers plus stale run records as missing decision evidence — not proof of idle or active strategies.

## Common Pitfalls

1. **Don't skip historical validation**: Even if live sources agree, always check vs yesterday's close
2. **Don't trust single sources**: If only Moomoo responds, mark as LOW confidence
3. **Don't ignore price spread**: >5% disagreement between sources is a red flag
4. **Don't hardcode sources**: The pattern works with any combination of historical + live sources
5. **Don't forget rate limits**: yfinance and Alpha Vantage have strict rate limits (5 req/min)

## Testing

All modules compile and integrate:
- `trading/shared/scanner.py` ✓
- `trading/shared/market_data.py` ✓
- `trading/premkt/premkt_daemon.py` ✓
- `trading/rth/rth_scalper.py` ✓

## References

- `references/cross-validation-architecture.md` - Detailed implementation notes from 2026-08-07 session

## Related Skills

- `trading-infrastructure` - Overall trading system architecture
- `market-data` - Data source configuration and rate limits
- `momentum-trading-strategy-research` - Strategy research and backtesting
