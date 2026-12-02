---
name: market-data-pipeline
description: Market data pipelines -- TradingView screener API, Yahoo Finance (rate-limited), options data, premarket gappers, breakout scanners. Use for building trading dashboards, cron-based market scans, and real-time equity monitoring.
version: 2.1.0
author: Hermes Agent
metadata:
  hermes:
    tags: [trading, market-data, stocks, options, screener, crypto]
---

## Active Trading Scripts

Five market scan scripts run against TradingView screener API (CoinGecko fallback for crypto):

0. **top-gainers-realtime.py** — Top gainers by price movement (every 3 min, Mon-Fri 4AM-8PM ET)
   - Filters: No float/catalyst gating — pure price movement + volume
   - Sorts by % change DESC, stars top 5 priority targets
   - `--top 10 --min-change 5 --min-volume 50000`
   - Cron job: `top-gainers-scanner` (id: 726b46bc61cc)

1. **breakout-smallcaps.py** — Breakout small-caps scan (every 15min, Mon-Fri 6AM-8PM CT)
   - Filters: <$20 price, <$5B mcap, >100K volume
   - `--limit 12` (full) or `--limit 6` (5-min mode when in_trade.flag exists)
   - Cron job: `breakout-smallcaps-scan` (id: e50616a4100d)

2. **premarket-gappers.py** — Premarket gappers scan (Mon-Fri 6AM+7AM CT)
   - Filters: <$50 price, <$20B mcap, >10% premarket gap
   - `--limit 15`
   - Cron job: `premarket-gappers-scan` (id: 6633c15fca6f)

3. **options-speculative.py** — Speculative stocks for options (Mon-Fri 7AM+12PM CT)
   - Filters: $2-$75, >$200M mcap, >200K volume, sorted by beta x volume
   - `--limit 20`
   - Cron job: `options-speculative-scan` (id: 443c82a5bd43)

4. **crypto-scanner.py** — Crypto markets scanner (evenings + weekends)
   - Filters: >$100M mcap, >15% 24h change (configurable)
   - `--limit 12 --min-change 15`
   - Cron jobs: `crypto-scanner-evening` hourly 9PM-5AM CT daily, `crypto-scanner-weekend` 4x/day Sat-Sun
   - CoinGecko fallback when TradingView rate-limits

## 5-Minute Trade Mode

When you're in a trade, the breakout-smallcaps scanner switches to 6-line summaries:
- **Activate**: `echo 1 > C:\Users\germi\AppData\Local\hermes\scripts\in_trade.flag`
- **Deactivate**: `del C:\Users\germi\AppData\Local\hermes\scripts\in_trade.flag`

## Alpaca WebSocket Streaming

Real-time market data and trade updates via Alpaca's WebSocket API. Two separate streams:

**Trade Updates** (order fills, cancels, replacements):
- Endpoint: `wss://paper-api.alpaca.markets/stream` (paper) / `wss://api.alpaca.markets/stream` (live)
- Binary frames on paper API (not text frames)
- Subscribe: `{"action":"listen","data":{"streams":["trade_updates"]}}`
- Events: `fill`, `partial_fill`, `canceled`, `expired`, `new`, `replaced`, `rejected`
- Each event includes the full order object + position_qty, price, qty

**Market Data** (trades, quotes, bars):
- Endpoint: `wss://stream.data.alpaca.markets/v2/iex` (IEX, free) / `v2/sip` (SIP, paid)
- Text frames, JSON arrays
- Auth: `{"action":"auth","key":"...","secret":"..."}` — must authenticate within 10 seconds
- Subscribe: `{"action":"subscribe","trades":["AAPL"],"quotes":["AAPL"],"bars":["*"]}`
- Message types: `t` (trade), `q` (quote), `b` (bar), `subscription`, `error`

**Crypto market data** (separate feed from stocks):
- WebSocket: `wss://stream.data.alpaca.markets/v1beta3/crypto/us` (Alpaca US)
- Kraken US: `wss://stream.data.alpaca.markets/v1beta3/crypto/us-1` (23 states)
- Kraken EU: `wss://stream.data.alpaca.markets/v1beta3/crypto/eu-1`
- REST: `https://data.alpaca.markets/v1beta3/crypto/us/latest/trades?symbols=BTC/USD`
- The IEX/SIP feeds (`v2/iex`, `v2/sip`) do NOT support crypto symbols
- Channels: trades, quotes, bars, dailyBars, updatedBars, orderbooks
- Orderbooks: full book on subscribe (`r:true`), then incremental updates (price+size pairs, `s:0` means remove)
- 24/7 availability — crypto markets never close
- All 73 crypto assets tradable on paper (BTC/USD, ETH/USD, etc.)

**News stream** (real-time market news):
- WebSocket: `wss://stream.data.alpaca.markets/v1beta1/news`
- Subscribe: `{\"action\":\"subscribe\",\"news\":[\"*\"]}` (all) or specific symbols
- Message type: `n` — includes headline, summary, author, content, symbols, source, url
- Auth via headers or message (same as other streams)

**Stocks 24/5 overnight trading** (via BOATS):
- Overnight: 8PM-4AM ET (Sun-Fri), limit orders only, 2x margin
- Pre-market: 4AM-9:30AM ET
- Regular: 9:30AM-4PM ET
- After-hours: 4PM-8PM ET
- Assets: all NMS securities (check `overnight_tradable` attribute)

**Test stream** (always available, even outside market hours):
- `wss://stream.data.alpaca.markets/v2/test` — use symbol `FAKEPACA`
- Python: `--feed test` (NOT `--test` — that flag is Node.js only)
- Node.js: `--test` or `--feed test` (both work)

**Connection limits:** Usually 1 connection per endpoint per user. Opening a second returns error 406.

## Alpaca MCP Server (alpaca-mcp-server):**
- Package: `uvx alpaca-mcp-server` (FastMCP 3.3.1, 62 tools)
- Add to Hermes: `hermes mcp add alpaca --command uvx --args alpaca-mcp-server --env ALPACA_API_KEY=xxx --env ALPACA_SECRET_KEY=xxx`
- Config goes to `~/.hermes/config.yaml` under `mcp_servers.alpaca`
- Tools available: `get_account_info`, `place_stock_order`, `get_orders`, `get_all_positions`, `get_stock_bars`, `get_crypto_snapshot`, `get_option_chain`, etc.
- **Options scanning**: Use `get_option_chain` (NOT `get_option_contracts`) — it returns greeks, IV, quotes in one call. See `options-momentum-strategy` skill's `references/alpaca-options-mcp-workflow.md` for full workflow.
- Pitfall: `hermes mcp add --env` may not store all variables correctly — verify with `grep -A 10 alpaca ~/.hermes/config.yaml` or on Windows: `grep -A 10 alpaca /c/Users/germi/AppData/Local/hermes/config.yaml`
- Pitfall: `hermes mcp test` has short timeout; uvx servers need a few seconds to start. If test fails but `uvx alpaca-mcp-server` runs manually, the config is fine — just restart Hermes to pick up tools.
- Verify: `hermes mcp list` should show `✓ enabled` with tool count

**Standalone clients:**
- `scripts/alpaca_ws_client.py` — Python asyncio client (both streams)
- `scripts/alpaca_ws_client.js` — Node.js client (both streams)
- Usage: `python alpaca_ws_client.py --both --symbols AAPL,TSLA --feed iex`
- Python test stream: `--feed test` (NOT `--test` — that flag is Node.js only)
- Node.js test stream: `--test` or `--feed test` (both work)

**Hermes-trading integration:**
- API proxy: `api/src/services/alpacaWs.ts` (AlpacaWsProxy class)
- Routes: `/ws/trade-updates`, `/ws/market-data`, `/ws/crypto`, `/ws/news` on the CF Worker
- Frontend: `frontend/src/services/wsService.ts` (dual WebSocket connections)
- Architecture: Browser → CF Worker (WebSocketPair) → Alpaca WS
- Deploy: `cd api && npm run deploy` (wrangler deploy)
- **DO Architecture:** Durable Object per account with D1 + KV + Honcho — see `references/cloudflare-do-trading-architecture.md`
- **Settings API:** Provider keys, AI models, feature flags — see `references/settings-api.md`

**Pitfalls:**
- **Dual-key requirement for market data (CRITICAL):** Paper Alpaca keys work for trade updates (`paper-api.alpaca.markets/stream`) but CANNOT authenticate to the live market data stream (`stream.data.alpaca.markets`). You MUST use separate live data keys (`ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY`) for the market data WebSocket. See `automated-trading-bot` skill's `Dual-Key Pattern` pitfall and `references/dual-key-websocket-setup.md` for implementation.
- Paper trade updates use binary frames; market data uses text frames — handle both in the same client
- Alpaca WS auth must complete within 10 seconds or connection is dropped (error 404)
- Connection limit of 1 means you can't have both a standalone client and the web app connected simultaneously to the same endpoint
- `listen` action for trade_updates, `subscribe` action for market data — they use different protocol shapes
- Crypto WebSocket URL is `v1beta3/crypto/us`, NOT `v2/iex` — the IEX/SIP feeds reject crypto symbols with error 400
- Python script uses `--feed test`, NOT `--test` (that flag is Node.js only)

## Data Sources

- **TradingView Screener API** — Primary for stocks (replaced Yahoo Finance due to 429 rate limits)
  - 30-second timeout, exponential backoff on 429
  - `https://scanner.tradingview.com/america/scan` for US equities
  - `https://scanner.tradingview.com/crypto/scan` for crypto
- **CoinGecko** — Fallback for crypto when TV rate-limits
  - `https://api.coingecko.com/api/v3/coins/markets`
- **Alpaca WebSocket** — Real-time streaming (see section above)
  - Trade updates: order fills, cancels, position changes
  - Market data: live trades, quotes, bars for stocks/crypto/options

## Cron Schedule Reference (US Markets, CT timezone)

US Central Time = UTC-5 (CDT, summer). Always express cron in UTC:

| Window | CT | UTC | Cron Expr |
|--------|----|-----|-----------|
| Pre-market start | 6:00 AM | 11:00 | `0 11` |
| Market open | 9:30 AM (ET) / 8:30 AM | 13:30 | `30 13` |
| Market close | 4:00 PM (ET) / 3:00 PM | 21:00 | `0 21` |
| Extended end | 8:00 PM (ET) / 7:00 PM | 01:00+1 | `0 1` |

Mon-Fri stock scans: `*/15 11-1 * * 1-5` (6AM-8PM CT every 15min)
Pre-market gappers: `0 11,12 * * 1-5` (6AM + 7AM CT)
Options scans: `0 12,17 * * 1-5` (7AM + 12PM CT)
Crypto evenings: `0 2-10 * * *` (9PM-5AM CT hourly)
Crypto weekends: `0 12,18,0,6 * * 0,6` (4x/day Sat-Sun)

## Cron Delivery & Gateway Pitfalls

- **Gateway must be connected to Telegram before cron delivery works.** If the gateway process restarts, cron jobs that fire before the Telegram connection is established will fail with `Chat not found`. Fix: `hermes gateway restart` and wait for `✓ telegram connected` in logs before expecting delivery.
- **Cron `deliver=origin` delivers to the current session's chat/channel.** For Telegram DM sessions, this means the user's DM with the bot. Verify delivery by checking `hermes cron list` for `⚠ Delivery failed`.
- **Gateway log location:** `C:\Users\germi\AppData\Local\hermes\logs\gateway.log` (Windows — note: NOT under `~/.hermes/logs/` which is the WSL path).
- **Always restart the gateway after `.env` changes:** `hermes gateway restart` — the gateway reads `.env` at startup only.
- **Always restart the gateway after `.env` changes:** `hermes gateway restart` — the gateway reads `.env` at startup only.

## Windows Docker & File Writing Pitfalls

See `references/windows-docker-gotchas.md` for detailed gotchas including:
- `write_file` silent truncation with special characters (use Python `open().write()` instead)
- WSL Docker volume bind-mounts orphaned after WSL deletion
- Duplicate keys in docker-compose files
- Cron delivery timing with gateway Telegram connection

## Cron Script Argument Pitfall

The Hermes cron scheduler's `_run_job_script()` treats the entire `script` field as a filename — it does NOT parse arguments. Setting `script: "fast-market-scanner.py --tier peak --penny"` causes "Script not found" because it looks for a file literally named `fast-market-scanner.py --tier peak --penny`.

**Fix (applied locally):** Added `shlex.split()` to `cron/scheduler.py` (see `cron-scripting-patterns` skill, `references/scheduler-shlex-patch.md`).

**Workaround (before upstream fix):** Create thin wrapper scripts in `~/.hermes/scripts/` that call the main script with correct arguments:

```python
# scanner-peak.py — wrapper for fast-market-scanner.py --tier peak --penny
import subprocess, sys, os
script = os.path.join(os.path.dirname(__file__), "fast-market-scanner.py")
result = subprocess.run([sys.executable, script, "--tier", "peak", "--penny"],
    capture_output=True, text=True, timeout=120)
if result.stdout.strip():
    print(result.stdout.strip())
```

Current wrappers in use: `scanner-peak.py`, `scanner-active.py`, `scanner-quiet.py`.

**Also note:** `~/.hermes/scripts/` (cron scheduler resolves here) is a DIFFERENT directory from `~/AppData/Local/hermes/scripts/` (main scripts repo). Always copy scripts to `~/.hermes/scripts/` for cron jobs.

## Lessons

- Always verify external API dependencies work before assume they will continue
- Rate limits and API changes are common - build in fallback mechanisms
- When switching data sources, test thoroughly in both simple and full modes
- Scripts timeout at 30s -- optimize API calls to stay under limit
- Windows Python doesn't support `%-I` in strftime -- use `.lstrip("0")` instead
- TradingView america scanner doesn't support options-specific columns (options.open_interest, options.premium) -- use beta x volume as proxy for options speculativeness
- TradingView crypto scanner sometimes returns HTTP 400 -- use CoinGecko as fallback (`/coins/markets` endpoint)
- For "in a trade" dynamic frequency: use a flag file (e.g., `in_trade.flag`) checked by the cron prompt to switch between full/brief output modes
- **CRITICAL: Yahoo Finance screener endpoints return STALE data for penny/small-cap stocks (2026-06-10).** The `v1/finance/screener/predefined/saved?scrIds=day_gainers` showed CHOW at +7.38% when real price was +127% (+127.31% from `v8/finance/chart`). The `v7/finance/quote` endpoint returns 401 Unauthorized. For accurate real-time data on volatile movers, use `v8/finance/chart/{ticker}` endpoint or TradingView screener API instead. The TradingView `/america/scan` endpoint is the most reliable for real-time stock data.
