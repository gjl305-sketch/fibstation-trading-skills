# Data Freshness Cross-Reference Workflow

Verified 2026-07-31: Fib Station quotes endpoint returns stale data during pre-market.

## The Problem

The Fib Station `/api/hermes/quotes` endpoint returns data from a cached source (likely Alpaca snapshots) that doesn't update during pre-market hours (4AM-9:30AM ET). The actual Finnhub and Yahoo Finance routes (`/api/hermes/finnhub/quote`, `/api/hermes/yahoo/quote`) are NOT deployed — they return `{"error": "Not found"}`.

## Cross-Reference Sources

| Source | URL Pattern | Works Pre-Market | Notes |
|--------|-------------|-----------------|-------|
| StockMarketWatch | `https://stockmarketwatch.com/stock/{SYMBOL}/premarket` | ✅ Yes | Shows pre-market price, change %, volume, time stamp |
| Yahoo Finance | `https://finance.yahoo.com/quote/{SYMBOL}` | ✅ Yes | Shows overnight/pre-market price, day range |
| Investing.com | `https://www.investing.com/etfs/spdr-s-p-500` | ✅ Yes | Shows real-time with pre-market data |

## Verification Workflow (Step by Step)

```python
from hermes_tools import web_extract, web_search, terminal

# 1. Check Fib Station
r = terminal("curl -s --max-time 5 'http://127.0.0.1:5000/api/hermes/quotes?symbols=SPY,AAPL,QQQ'")

# 2. Cross-reference with StockMarketWatch
r2 = web_extract(["https://stockmarketwatch.com/stock/SPY/premarket"])

# 3. Compare
# Fib Station says $742.59, StockMarketWatch says $735.19
# Difference > 2% → Fib Station is stale
# Always report the discrepancy in the system status
```

## Real Example (2026-07-31 6:20 AM CT)

| Symbol | Fib Station (Stale) | Actual (StockMarketWatch) | Delta |
|--------|-------------------|--------------------------|-------|
| SPY | $742.59 (+1.79%) | $735.19 (+0.79%) | $7.40 |
| AAPL | $318.46 (-5.85%) | $333.84 (-1.29%) | $15.38 |
| CYCU | $2.84 (+76.4%) | $2.92 (+81.43%) | $0.08 |

## Rule

During pre-market hours (4AM-9:30AM ET), ALWAYS cross-reference the Fib Station quotes against at least one external source before reporting prices as live data. If the difference exceeds 2%, flag the Fib Station data as stale.