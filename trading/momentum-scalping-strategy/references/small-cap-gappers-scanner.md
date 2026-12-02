# Small Cap Gappers Scanner (`small_cap_gappers.py`)

## Overview
A lightweight standalone scanner at `C:\Users\germi\.hermes\scripts\small_cap_gappers.py` designed for cron-based Telegram delivery.

## What it does
- Fetches market movers from Alpaca's `/v1beta1/screener/stocks/movers` endpoint
- Filters for small caps: $2–$20 price, >5% gap, >500K volume
- Calculates true gap % from prior day's close
- Outputs formatted Telegram-ready message with emojis and trade plan
- Determines trading session (overnight, pre-market, peak momentum, lunch, afternoon, after-hours)

## Schedule
| Tier | Frequency | Window (ET) | Script |
|------|-----------|-------------|--------|
| **Telegram Scan** | Every 5 min | 4AM–9:30AM Mon-Fri | `small_cap_gappers.py` |

## Requirements
- `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` environment variables
- Alpaca data subscription (movers endpoint requires paid tier)
- `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` environment variables (for cron-based Telegram delivery)

## MCP Tool Fallback (when script env vars are missing)
When `ALPACA_API_KEY`/`ALPACA_SECRET_KEY` are not set in the environment, the standalone `small_cap_gappers.py` script fails immediately. However, the **Alpaca MCP tools** (`mcp_alpaca_get_market_movers`, `mcp_alpaca_get_most_active_stocks`, `mcp_alpaca_get_stock_snapshot`) use credentials from the Hermes MCP server config (`~/.hermes/config.yaml` → `mcp_servers.alpaca.env`) and work independently of shell env vars.

### Workflow demonstrated 2026-06-05 (After-Hours Scan — 7:07 PM ET):
1. Script failed: `ERROR: Set ALPACA_API_KEY and ALPACA_SECRET_KEY env vars` (Windows path with backslashes mangled by bash)
2. Corrected path: `python /c/Users/germi/.hermes/scripts/small_cap_gappers.py` (MSYS forward-slash path works)
3. Used `mcp_alpaca_get_market_movers(market_type="stocks", top=20)` for gainers/losers
4. Used `mcp_alpaca_get_most_active_stocks(by="volume", top=20)` for volume leaders
5. Cross-referenced symbols appearing in both lists (gainers + high volume)
6. Used `mcp_alpaca_get_stock_snapshot(symbols="...")` to get prior close and calculate true gap %
7. Applied script filters manually: $2–$20, >5% gap, >500K volume
8. Found **5 candidates** (after-hours session — unusual volume movers):
   - **SOXS**: +31.5% gap ($6.85 vs $5.21 prev), 23.5M vol — GAP_AND_GO
   - **TZA**: +10.7% gap ($4.70 vs $4.25 prev), 26.7M vol — GAP_AND_GO
   - **KEEL**: -13.7% gap ($5.12 vs $5.94 prev), 3.0M vol — GAP_AND_GO (SHORT)
   - **NOK**: -13.6% gap ($14.35 vs $16.61 prev), 11.3M vol — GAP_AND_GO (SHORT)
   - **BITO**: -5.1% gap ($8.21 vs $8.66 prev), 20.9M vol — BREAKOUT (SHORT)
9. Telegram delivery failed (missing TELEGRAM_* env vars) — output delivered directly to chat

**Key insight**: After-hours scan (7 PM ET) found leveraged ETFs (SOXS, TZA, BITO) and large caps (NOK) with high volume but these are **not typical small-cap gap-and-go candidates**. The scanner's $2–$20 filter caught them, but leveraged ETFs and $14+ stocks behave differently. Consider adding `asset_class` filter or excluding known ETF tickers for cleaner small-cap focus.

This MCP fallback is useful for cron jobs running in environments where shell env vars aren't propagated but the Hermes MCP server is configured.

## Output format
```
🔥 MOMENTUM SCANNER - PEAK MOMENTUM
Time: 09:45 AM ET | Wednesday
Filters: $2-$20 | >5% gap

🎯 3 CANDIDATES:

🟢 1. XYZ - GAP_AND_GO
   Price: $12.50 | Gap: +8.2%
   Volume: 1,250,000 | Prev: $11.55

📋 TRADE PLAN:
• Entry: Break of pre-market high
• Stop: 5% below entry
• Target: 2:1 risk/reward
• Size: 10% max position

⚠️ DYOR
```

## Path Handling in Cron Jobs (Windows + bash)
When running via `terminal` tool on Windows (which uses git-bash/MSYS), **use forward-slash MSYS paths**, not Windows backslashes:
- ❌ `C:\Users\germi\.hermes\scripts\small_cap_gappers.py` — mangled by bash escaping
- ✅ `/c/Users/germi/.hermes/scripts/small_cap_gappers.py` — works correctly

Cron jobs created via Hermes use the same bash environment. Always test the path manually first: `python /c/Users/germi/.hermes/scripts/small_cap_gappers.py`.

## Integration
This script runs independently of the TradingView-based `fast-market-scanner.py`. It uses Alpaca's native movers endpoint and is simpler (no TradingView rate limits, no external API). Use as a backup/alternative when TradingView is unavailable or for pure Alpaca-based scanning.

## Telegram Delivery Note
The Hermes cron job system handles Telegram delivery automatically when the job output is printed to stdout. The cron job configuration should have the Telegram chat ID configured. Direct API calls to `api.telegram.org` from within the script are NOT needed — the cron wrapper handles it.