# Movers Data Source Chain (2026-07-27)

## Problem
Dashboard showed stale Friday data on Monday pre-market. The moomoo poller file was 10 days old (July 17). Alpaca screener only works during regular hours.

## Solution
3-tier fallback in `hermes_bridge_ext.py` → `get_movers()`:

1. **Moomoo poller** (`cron/moomoo_movers.json`) — live, <3 min old
2. **yfinance via Alpaca universe** — Alpaca screener gets the list, yfinance fetches LIVE prices
3. **Alpaca screener** — regular hours only, stale on pre-market

## User Corrections
- "dont use screener what about yfinance" — prefers yfinance over TradingView screener
- "moomoo has an endpoint for top gainer, premarket too" — but Moomoo OpenD rank endpoints return "Unknown protocol ID" on current version

## What Was Tried
1. TradingView screener with `premarket_change` columns — works but user doesn't want screener
2. Moomoo `get_us_pre_market_rank()` — "Unknown protocol ID" (OpenD too old)
3. Moomoo `get_top_movers_rank(Market.US)` — error -1
4. yfinance `fast_info.last_price` — returns LIVE pre-market prices ✅

## yfinance Pattern
```python
import yfinance as yf
t = yf.Ticker(sym)
info = t.fast_info
last = info.last_price      # live pre-market price
prev = info.previous_close  # last close
chg_pct = ((last - prev) / prev) * 100
```

## Verified Results (2026-07-27 09:25 ET)
```
EDBL     $8.30 (prev $3.12) +166.0%
FBRX     $76.44 (prev $54.80) +39.5%
ENTX     $2.80 (prev $2.05) +36.6%
VEEE     $16.70 (prev $13.00) +28.5%
```

## Server Restart Required
After editing `hermes_bridge_ext.py`, must restart Fib Station server:
1. Kill ALL python processes with `windows_fib_station_server` in cmdline
2. Delete `scripts/__pycache__/` to avoid stale bytecode
3. Start with `python -B scripts/windows_fib_station_server.py`
4. Verify: `curl http://127.0.0.1:5000/api/hermes/movers?top=5` shows `source: yfinance`
