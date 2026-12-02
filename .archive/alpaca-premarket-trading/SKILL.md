---
name: alpaca-premarket-trading
description: Alpaca premarket/extended-hours trading workflow — order types, API constraints, stop-loss timing, and position sizing for gap-up momentum setups.
category: trading
tags: [alpaca, premarket, extended-hours, momentum, gap-trading, risk-management]
version: 1.2
---

# Alpaca Premarket Trading Workflow

## Trigger
- Scheduled cron job for **Monday 8:05 AM ET** (Alpaca extended-hours premarket open = 8:00 AM ET Monday–Friday)
- Manual premarket scan for gap-up momentum setups during 8:00–9:30 AM ET window
- **No Sunday evening session** — Alpaca clock shows market CLOSED until 8:00 AM ET Monday

## Core Rules (v2.2/v2.3)

### Entry Criteria
| Tier | Price Range | Gap | Volume | Spread |
|------|-------------|-----|--------|--------|
| Penny | $0.10–$5 | >15% | ≥10× avg | <3% |
| Small Cap | $2–$20 | >5% | ≥5× avg | — |

### Portfolio Limits
- Max 10 open positions
- Max 15 unique stocks/day (re-entries exempt)
- Max 15 orders/day
- Position ≤10% portfolio (starter = half = 5%)
- Penny circuit breaker: 2 penny losses → no more pennies today

### Order Rules
- **LIMIT ONLY** in premarket (no market orders)
- Limit at current ask or slightly above
- `extended_hours: true`, `time_in_force: "day"`
- Scale-out: 50% at +5%, 30% at +10%, trail rest
- Quick flip OK: 3-min scalps on gap + volume confirmation

### Alpaca API Constraints (Critical)

| Order Type | Extended Hours | Notes |
|------------|----------------|-------|
| `limit` (buy) | ✅ Allowed | Primary entry method |
| `market` | ❌ Rejected | Never use in premarket |
| `stop` | ❌ Rejected | "stop orders not eligible for extended hours" |
| `stop_limit` | ❌ Rejected | "stop_limit orders not eligible for extended hours" (confirmed 2026-06-08) |
| `bracket` | ❌ Rejected | "bracket orders do not support extended hours trading" (error 40310000, confirmed 2026-06-08) |
| `oto` | ❌ Rejected | "oto orders do not support extended hours trading" (error 40310000, confirmed 2026-06-08) |

> **CORRECTION (2026-06-08):** Previous version claimed bracket orders work in premarket. **They do NOT.** Both bracket orders and stop_limit orders are rejected with extended_hours=true. Only simple limit orders work in premarket.

### Wash Trade Protection

Alpaca rejects any sell-side order (stop, stop_limit) where the sell limit/stop price is **below** an existing buy limit price for the same symbol. Error: `potential wash trade detected... sell limit price should be greater than existing buy limit price`.

This applies even when the buy order is **unfilled** and in `accepted` status, and in **both extended and regular hours**.

**Workaround options (tested):**
1. **Sequential placement (only reliable method):** Place limit buy in premarket → wait for fill → place stop at 9:30 AM ET
2. **Cancel buy first:** Cancel premarket limit buy, then place stop — but lose queue position (not recommended)
3. **Bracket order with extended_hours: false** — Only works if placed at/before 9:30 AM ET; premarket bracket fails
### Premarket Voice Alert Workflow (Cron-Verified)

When the cron job detects quality setups:

1. **TTS Generation:** Use `text_to_speech` tool. 
2. **Delivery (Voice + Text):** 
   - `hermes send --to telegram:CHAT_ID` works for text/voice IF `chat_id` is explicit.
   - Use `sendAudio` endpoint via Telegram Bot API for MP3 files (voice notes).
   - Use `performer` and `title` fields in `sendAudio` (ASCII only).
   - Send formatted text via `sendMessage` (JSON payload, `parse_mode='HTML'`) in a separate API call.
   - If `hermes send` times out (common in cron), use `curl` direct bot API call with explicit token/chat_id.
   - **Crucial:** Never use `${VAR}` expansion for bot tokens in MSYS/bash — always inline tokens in URL strings to prevent malformed requests.
   - **Crucial:** `sendAudio` with local file requires ASCII-only `title` field; `sendVoice` requires OGG format, always use `sendAudio` for MP3.


### Sequential (Only Reliable Method — Brackets/OTO Fail in Premarket)

1. **Check state** — `mcp_alpaca_get_all_positions`, `mcp_alpaca_get_account_info` if MCP tools are loaded. If they are missing/unreachable, use REST fallback to `/v2/positions` and `/v2/account` with env/config credentials; never trust stale hardcoded keys in old scripts. Today's account P&L = `equity - last_equity`; position intraday P&L sum is only a partial view.
2. **Clear stale orders** — `mcp_alpaca_get_orders(status="open")` → cancel all open limit buys for target symbols from prior runs (prevents wash trade blocks + order count bloat)
3. **Scan** — web_search "pre-market stock movers" + volume filters; also `mcp_alpaca_get_most_active_stocks`, `mcp_alpaca_get_market_movers(market_type="stocks")`; use TradingView **Gappers** tab (not Gainers) for true gap%
4. **Size** — starter = 5% portfolio / limit_price (round down to 100-share lots)
5. **Place limit buys** — `mcp_alpaca_place_stock_order` with `extended_hours: true`, `type: "limit"`, `limit_price` at current ask
6. **Monitor fills** — watch for fills at market open (9:30 AM ET)
7. **Place stops** — at 9:30 AM ET, after fill confirmed: `type: "stop"` (or `stop_limit` with limit > entry price) at 5% below avg fill, `extended_hours: false`

> **Why not bracket/OTO?** Tested 2026-06-08: bracket orders with `extended_hours: true` reject with 40310000 "bracket orders do not support extended hours trading". OTO orders with `extended_hours: true` also reject with 40310000 "oto orders do not support extended hours trading". stop_limit also rejects with 42210000 "stop_limit orders are not eligible for extended hours trading". Sequential is the only working pattern.

## Position Sizing Formula
```
portfolio_value = account.equity (or portfolio_value)
max_position = portfolio_value * 0.10
starter_position = max_position * 0.50  # half-size
qty = floor(starter_position / limit_price / 100) * 100
```

## Example Orders (from 2026-06-08 session)

| Symbol | Qty | Limit | Stop (5%) | Notional |
|--------|-----|-------|-----------|----------|
| RMSG | 1700 | $3.13 | $2.97 | $5,321 |
| BGMS | 1940 | $2.79 | $2.65 | $5,413 |
| SMTK | 9150 | $0.60 | $0.57 | $5,490 |
| DEVS | 7800 | $0.70 | $0.67 | $5,460 |
| MASK | 1100 | $4.87 | $4.63 | $5,357 |
| BCDA | 4550 | $1.19 | $1.13 | $5,415 |
| MRLN | 590 | $9.18 | $8.72 | $5,416 |

## Pitfalls

0. **No shorting — Alpaca free/paper tier does not support it.** All premarket entries are LONG only. Never place sell-short orders. If the setup requires profiting from a price decline, skip it.
1. **Bracket orders fail in premarket** — Error 40310000 "bracket orders do not support extended hours trading" (confirmed 2026-06-08). Only simple limit orders work in premarket.
2. **Stop orders fail in premarket** — Error 42210000 "stop orders not eligible for extended hours trading". Must wait for 9:30 AM ET.
3. **Stop_limit orders fail in premarket** — Error 42210000 "stop_limit orders not eligible for extended hours trading" (confirmed 2026-06-08).
4. **OTO orders fail in premarket** — Error 40310000 "oto orders do not support extended hours trading" (confirmed 2026-06-08, second run). No complex order class (bracket, OTO, OCO) works with `extended_hours: true`.
5. **Wash trade protection is aggressive** — Blocks ANY sell order (stop/stop_limit) where sell price ≤ unfilled buy limit price, even with `extended_hours: false` on the sell order. Sequential (wait for fill) is the only workaround.
6. **Odd lots** — Alpaca may reject non-100-share lots for some symbols; round to 100s.
7. **Extended hours liquidity** — wide spreads; limit at ask, not mid.
8. **mcp_alpaca_get_market_movers requires market_type** — Must pass `market_type: "stocks"` (or `"crypto"`); calling without args returns "invalid market type" error.
9. **TradingView Gainers ≠ Gappers** — Gainers sorts by % change from prev close; Gappers shows true gap% from prev close to premarket open. Use Gappers for gap-trading setups.
10. **Parameter types are strings** — `qty` and `limit_price` must be passed as strings (e.g., `"2900"`, `"1.72"`), not numbers — API returns validation error for numeric types.
11. **Duplicate orders accumulate across runs** — Each cron execution leaves open orders; must cancel previous run's orders before placing new ones to avoid wash trade blocks and order count limits (max 15/day). Use `mcp_alpaca_get_orders(status="open")` then cancel all for target symbols.
12. **Price pullback between runs is significant** — In this session, RMSG pulled back 50% ($3.25 → $1.61) and BGMS 40% ($2.85 → $1.72) in ~8 minutes. Always use current ask for limit price, not gapped open price.
13. **Alpaca quotes are stale during premarket** — `mcp_alpaca_get_stock_latest_quote` returns last regular/extended session quotes (e.g., Fri 8 PM), not live premarket bid/ask. Use for reference only; get live premarket price from TradingView Gappers.
14. **Benzinga blocked by Cloudflare** — Automated access to benzinga.com/premarket now fails with Error 1015 rate limit. TradingView is the reliable primary scanner.
15. **Cron timing critical** — Sunday 8 PM ET premarket "first push" lasts ~30-60 min. Cron run at 11 PM ET (3 hours late) misses the scalp window entirely. Must run at 8:05 PM ET sharp.
16. **mcp_alpaca_get_most_active_stocks shows regular session** — Returns prior regular session volume (e.g., Fri close), NOT premarket volume. Don't use for premarket scanning.
17. **Re-entries exempt from 15/day unique stock cap** — Holding a stock from prior session (e.g., MRLN) doesn't count toward today's 15 unique stock limit.
18. **Sunday 8 PM session may not support orders** — Alpaca clock shows market CLOSED with next_open = Monday 9:30 AM ET. Premarket order placement at 8 PM ET Sunday may be rejected or not truly live.
19. **MCP server may need warm-up after idle** — 3 consecutive connection failures auto-resolved after ~30 second wait. Brief pause before retry is effective.
20. **Always cancel stale orders before new run** — Use `mcp_alpaca_cancel_all_orders` at workflow start to prevent wash trade blocks, order count bloat, and queue position loss at worse prices.
21. **MCP server can become fully unreachable** — After initial failures, server returns "MCP server 'alpaca' is unreachable after 3 consecutive failures" with auto-retry countdown that may not actually recover. All trading tools (quotes, orders, account) fail simultaneously. Pre-flight health check + graceful degradation (queue candidates, retry next cycle) needed. Documented in `references/premarket-session-2026-06-07-mcp-outage.md` (first run) and `references/premarket-session-2026-06-07-mcp-outage-v2.md` (second run, 8 PM ET scheduled).
22. **Alpaca premarket hours: 8:00 AM – 9:30 AM ET Monday–Friday only** — No Sunday evening session. Clock `next_open` = 9:30 AM ET (regular); extended-hours trading starts at 8:00 AM ET. Cron running at 12:05 AM ET Monday (4h after "Sunday 8 PM" assumption) finds zero live data. Schedule cron for **8:05 AM ET Monday** for true first-push capture. Validated in `references/premarket-session-2026-06-08-early-monday.md`.
23. **Asset tradability not guaranteed** — TradingView scanners show symbols that may not be tradable on Alpaca (e.g., HKIT rejected with "asset is not tradable"). Pre-check via `mcp_alpaca_get_asset` or handle 422 rejection gracefully.
26. **Browser console extraction** — `browser_console` can extract full TradingView table data programmatically (100+ rows in milliseconds). Use `Array.from(document.querySelectorAll('table tbody tr')).map(...)` for repeatable, auditable scanner data. Works on all market-mover tabs (Gappers, Gainers, Most Active, Gap).
27. **Automated Scanner Scripting** — Scripts such as `premarket-alert.py` often function as scaffolding stubs. When executing, rely primarily on `mcp_alpaca_get_market_movers` and `mcp_alpaca_get_asset` for live, verifiable data instead of trusting pre-written script logic. Patch or update production scanning scripts with this direct API-first approach.
28. **Alpaca MCP tools may not be loaded in every session** — If `get_all_positions` / `get_account_info` are unavailable, do not stall. Use the REST fallback documented in `references/alpaca-mcp-rest-fallback-2026-06-09.md`: `/v2/positions`, `/v2/account`, env credentials first, then `config.yaml`, and never print secrets.
29. **Account P&L differs from position P&L** — `equity - last_equity` is the total account day P&L. `sum(unrealized_intraday_pl)` across positions can differ because realized trades, cash movement, fees, and account adjustments are included at the account level.
25. **Cron "Sunday 8 PM ET" timing confusion** — User-specified "Monday premarket starts 8 PM Sunday ET" but Alpaca has NO Sunday 8 PM session. Monday premarket = 8:00 AM ET. Cron running at ~12:24 AM ET Monday (4.5h after intended) still accepted limit orders (queued for 8 AM Monday) but missed any true Sunday evening liquidation window. Validated in `references/premarket-session-2026-06-07-first-sunday.md`.
26. **Benzinga access intermittent** — Previously blocked by Cloudflare (Error 1015); accessible in 2026-06-07 run at ~7:44 PM EDT. TradingView Gappers remains primary reliable scanner. Don't hard-depend on single source.
30. **Alpaca free tier WebSocket returns HTTP 404** — Both `wss://stream.data.alpaca.markets/v2` and `/v1` reject connections with "server rejected WebSocket connection: HTTP 404" when using free/paper tier live data keys (AKX...). This is a durable platform limitation, not a transient error. **Workaround**: Use REST polling via `/v2/stocks/snapshots?symbols=AAPL,QQQ,SPY` every 5-10 seconds. The snapshots endpoint returns latestTrade, latestQuote, and dailyBar — sufficient for position monitoring and scanner confirmation. Script: `alpaca_market_stream.py` in `~/AppData/Local/hermes/scripts/`.
31. **Alpaca `/v2/stocks/snapshots` rejects crypto symbols** — Passing `BTC/USD` or `ETH/USD` in the symbols parameter returns HTTP 400 "Bad Request". Crypto and stocks use different API endpoints. **Fix**: Filter crypto symbols (contain `/`) from stock queries: `stock_symbols = [s for s in symbols if "/" not in s]`. Query crypto separately via CoinGecko API or `/v2/crypto/bars` if available on your tier.
32. **Second Alpaca account crypto_status** — The live account (`ALPACA_LIVE_DATA_API_KEY`) may have `crypto_status: INACTIVE`. Check via `GET /v2/account` → `crypto_status` field. If INACTIVE, crypto orders will fail silently or return errors. User must enable crypto via Alpaca dashboard manually — no API to activate. The paper account (`PK...` prefix) typically has `crypto_status: ACTIVE` by default.

## Canonical Risk Parameters (2026-07-31, revised)

> **Strategy revision (2026-07-31):** 8% trailing stop, no scale-outs, no profit target.
> Trail does all the work. Full position in, full position out.
> See `trading/germ-strategy` for source of truth.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView screener) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **8% fixed (never changes)** | Backtest-verified optimal (PF 21.27x) |
| Hard stop | **8%** | Same as trail — only protection in premarket |
| Scale-out | **NONE** | Full position, no partial exits |
| Profit target | **NONE** | Trail does all the work — no cap on winners |
| Stop movement | NEVER ratcheted | Trailing stop is fixed at 8% |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | **Only during regular market hours** (9:30 AM – 4 PM ET) |
| Premarket protection | Hard 8% stop only — no trailing in premarket |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |
## References

- `references/alpaca-api-constraints.md` — detailed API error codes and workarounds (updated 2026-06-08: bracket orders fail in premarket, sequential only)
- `references/premarket-session-2026-06-08.md` — prior session using sequential limit buys + delayed stops (legacy approach)
- `references/premarket-session-2026-06-07-late.md` — **2026-06-07 ~11 PM ET failed run**: cron ran 3 hours late; no setups; Alpaca quotes stale; Benzinga blocked; TradingView primary; spread filtering critical; "don't chase" rule enforced
- `references/premarket-session-2026-06-07-mcp-outage.md` — **2026-06-07 ~11 PM ET failed run**: MCP server unreachable; all trading tools failed; 3 qualified candidates missed; mitigation strategies documented
- `references/premarket-session-2026-06-07-mcp-outage-v2.md` — **2026-06-07 ~8 PM ET scheduled run**: MCP server unreachable; 2 qualified candidates (SMTK, BGMS) missed; comparison to prior outage same day; health check pattern reinforced
- `references/premarket-session-2026-06-07-successful.md` — **2026-06-07 ~11:51 PM ET successful run**: MCP available; placed BGMS limit buy (2000 @ $2.73); wash trade protection blocked premarket stop; sequential pattern confirmed; only BGMS passed all criteria
- `references/premarket-session-2026-06-08-sequential.md` — **first run 2026-06-08**: sequential limit buys for BGMS + RMSG at higher prices ($3.25/$2.85); bracket/stop/stop_limit all fail in premarket; wash trade protection blocks premarket stops; stops to be placed at 9:30 AM ET
- `references/premarket-session-2026-06-08-second-run.md` — **second run 2026-06-08** (~8 min later): limit buys at pulled-back prices ($1.61/$1.72); cancelled 6 prior orders; **OTO orders also fail in premarket**; same sequential-only pattern
- `references/premarket-session-2026-06-08-third-run.md` — **third run 2026-06-08** (~11 PM ET / 03:18 UTC): MCP server 3x failures auto-resolved after 30s; cancelled 25+ stale orders; placed 6 limit buys (BGMS, RMSG, SMTK, MRLN re-entry, MTVA, HKIT); re-entries exempt from daily cap; cron 3hr late still captured setups
- `references/premarket-session-2026-06-07-browser-extraction.md` — **2026-06-07 8 PM ET session**: browser console extraction from TradingView Gappers + Most Active tabs; placed 4 limit buys (SMTK, BGMS, RMSG, BESS) without Alpaca snapshot verification; HKIT rejected as "not tradable"; string params confirmed; cron ran at correct 8 PM ET timing
- `references/premarket-session-2026-06-08-early-monday.md` — **2026-06-08 12:05 AM ET run**: Cron ran 4h after intended 8 PM ET Sunday; Alpaca clock confirmed market CLOSED, premarket starts 8:00 AM ET Monday; all snapshots from Fri 6/5; no trades; validated correct cron timing = 8:05 AM ET Monday
- `references/premarket-session-2026-06-07-first-sunday.md` — **2026-06-07 8:24 PM ET intended / 2026-06-08 12:24 AM ET actual**: First Sunday session attempt; cron ran 4h late (Monday 12:24 AM ET); Benzinga accessible; TradingView Gappers primary; placed BGMS + RMSG limit buys at Friday-close prices; sequential pattern confirmed; no Sunday 8 PM session exists on Alpaca
- `references/premarket-session-2026-06-07-monitoring.md` — **2026-06-08 12:33 AM ET run**: Cron ran 4.5h after user's stated "8 PM Sunday ET"; Alpaca clock confirmed NO Sunday 8 PM session (next_open = Monday 9:30 AM ET); found 5 existing premarket limit orders from prior run; MCP intermittent but functional after warm-up; monitor-only — no new orders placed
- `references/alpaca-mcp-rest-fallback-2026-06-09.md` — **MCP tool fallback**: when Alpaca MCP tools are not exposed, use REST `/v2/positions` + `/v2/account`, env/config credentials, and account-level `equity - last_equity` for day P&L