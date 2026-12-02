# Session 2026-07-23: Order Types, Event Architecture, and Multi-Broker Setup

## Critical Order Type Rules (User-Corrected)

### NO MARKET ORDERS — Ever
User explicitly corrected: "limit stop during extended hours and trailing stops during reg hours."
The ruthlessscaler was using `place_market_sell()` for all exits. This is WRONG.

**Correct behavior by session:**
| Session | Stop Type | Order Type | Alpaca Field |
|---------|-----------|------------|--------------|
| Extended hours (4-9:30AM, 4-8PM ET) | Limit sell at stop price | `type: "limit"` | `extended_hours: true` |
| Regular hours (9:30AM-4PM ET) | Trailing stop (native) | `type: "trailing_stop"` | `trail_percent: "3.00"`, `time_in_force: "gtc"` |

**Why:** Market orders are rejected during pre-market on Alpaca. Even during regular hours, market orders on thin stocks get destroyed by spread.

### Alpaca Extended Hours Order Restrictions
- `extended_hours: true` ONLY works with `type: "limit"`
- Stop orders: REJECTED (422: "stop orders are not eligible for extended hours trading")
- Bracket orders: REJECTED (403: "bracket orders do not support extended hours trading")
- Trailing stop orders: REJECTED in extended hours
- **Workaround:** Place limit sell at stop price with `extended_hours: true`

### Moomoo SDK Order Types
- `OrderType.NORMAL` — limit order (works in all sessions)
- `OrderType.TRAILING_STOP` — native trailing stop (regular hours only)
  - Requires: `trail_type=TrailType.PERCENTAGE`, `trail_value=3.0`
- `fill_outside_rth=True` — enables extended hours execution
- Only limit orders allowed during 24-hour trading

### Alpaca Position Lock Pitfall (2026-07-23)
**Pending orders LOCK shares.** If you have a sell limit for 1000 shares, you can't place another sell for the same 1000 shares — Alpaca returns 403 "insufficient qty available."

**Fix:** Always cancel existing orders BEFORE placing new ones. The `cancel_all_orders_for(symbol)` function handles this.

### Short Positions Consume All Margin (2026-07-23)
CRNX short (-1000 shares, -$83K) consumed ALL buying power on Alpaca paper account.
- Shorts require ~50% of short value as margin
- With $77K equity, a single $83K short = $0 buying power
- **Rule:** Momentum scalping is LONG-ONLY. No shorts on paper account.
- If shorts exist from prior sessions, flatten them immediately.

## Event-Driven Architecture (Replaces Polling)

### Problem with Polling
Cron jobs running every 2-3 minutes poll Alpaca REST API blindly:
- 90% of polls return "nothing changed"
- Wastes API calls (Alpaca rate limits at 200 req/min)
- Delays reaction to fills/stops by up to 3 minutes

### Solution: Event Daemon + Cron Hybrid
```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│ Alpaca WebSocket │────▶│ Event Daemon     │────▶│ Dashboard (SSE)  │
│ (trade_updates)  │     │ :5002            │     │ Real-time push   │
└─────────────────┘     │                  │     └──────────────────┘
                        │ • REST poll 60s  │
┌─────────────────┐     │ • WS trade_updates│    ┌──────────────────┐
│ Moomoo OpenD    │────▶│ • Push callbacks │────▶│ Telegram alerts  │
│ (ORDER push)    │     │ • SSE streaming  │     │ On fills/stops   │
└─────────────────┘     └──────────────────┘     └──────────────────┘
                                │
                        ┌───────▼───────┐
                        │ Cron Job      │
                        │ (every 3 min) │
                        │ Scanner cycle │
                        └───────────────┘
```

**Key insight:** The daemon handles real-time events (fills, cancels, rejects) via push. The cron job handles the scan→rank→enter cycle. They're complementary, not competing.

### Alpaca WebSocket (trade_updates)
- Connect to `wss://paper-api.alpaca.markets/stream`
- Auth with API key + secret
- Subscribe to `trade_updates` stream
- Events: `fill`, `partial_fill`, `canceled`, `expired`, `rejected`, `new`
- **Requires:** `websocket-client` pip package (not installed by default)
- **Fallback:** REST polling every 60s if WS unavailable

### Moomoo OpenD Push
- `trade_ctx.subscribe([SubType.ORDER], subscribe_push=True)`
- `trade_ctx.set_handler(SubType.ORDER, callback)`
- Callback fires on order status changes
- **Critical:** Must close context to avoid hang (non-daemon thread)

### Dashboard SSE (Server-Sent Events)
- Endpoint: `GET /events/stream`
- Dashboard connects via EventSource
- Server pushes JSON events as they happen
- Replaces client-side polling intervals

## Multi-Broker Setup

### Profile Architecture
- **hermes-trading profile:** Runs BOTH Alpaca AND Moomoo scalpers
- Same cron scheduler, same Telegram bot, same OpenD connection
- One profile = one trading desk

### Moomoo SDK Installation
```bash
pip install moomoo-api  # v10.9.6908+
# Requires OpenD running on port 11111
```

### Moomoo Scalper Script
`moomoo-ruthless-scalper.py` — same strategy as Alpaca ruthlessscaler but uses Moomoo SDK:
- `OpenSecTradeContext` for trading
- `OpenQuoteContext` for quotes (subscribe first!)
- `TrdEnv.SIMULATE` for paper trading
- `SecurityFirm.FUTUSECURITIES` for US stocks

### Fib Station Dashboard Extension
To add a new trading desk tab:
1. Create HTML file in project root (e.g., `moomoo-desk.html`)
2. Add filename to `_PUBLIC_ROOT_FILES` in `windows_fib_station_server.py`
3. Restart Fib Station server
4. Access at `http://127.0.0.1:5000/<filename>`

### Daemon Port Assignments
| Port | Service | Purpose |
|------|---------|---------|
| 5000 | Fib Station | Dashboard UI + API |
| 5002 | Event Daemon | Alpaca/Moomoo events + SSE |
| 11111 | Moomoo OpenD | SDK gateway |
| 20128 | OmniRoute | AI gateway |
| 3000 | WorldMonitor | Intelligence (when running) |
