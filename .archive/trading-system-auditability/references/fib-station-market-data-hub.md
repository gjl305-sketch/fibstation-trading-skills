# Fib Station Market Data Hub

## Overview

Fib Station (port 5000) is the centralized market data hub for all Cloudflare desk Workers. Workers consume market data exclusively via preflight packets — they never poll brokers directly for market data.

## Architecture

### Preflight Market View (`_preflight_market_view()`)

One bounded public scan shared by all desks, combining:
- Yahoo top-5 gainers (equity movers)
- CoinGecko crypto movers
- Alpaca shared streams (market, crypto, news)
- Catalyst search coordinator (news/catalyst detection per symbol)
- Fibonacci + pattern analysis via `_preflight_symbol_analysis()` → `fibonacci_and_pattern()`
- Market breadth via `_market_breadth()`

### Preflight Packet Store (`PreflightPacketStore`)

Per-desk packet materialized from shared market view + per-desk broker snapshot + research insight. Fields:
- `sharedMarket.equity/crypto` (movers, status, capturedAt)
- `sharedMarket.technicalBreakdown` (fibonacci levels, patterns)
- `sharedMarket.news` (catalyst results)
- `latestQuotes` (validated quotes)
- `broker_clock`, `snapshot`, `research_insight`
- `dataGaps` (list of missing data)
- `state`: `ready` / `degraded` / `expired`

### Shared Streams (`_refresh_shared_market_streams()`)

One server-owned Alpaca stream per asset class:
- `alpaca:market` — equity trades/quotes/bars
- `alpaca:crypto` — crypto trades/quotes/bars/orderbooks
- `alpaca:news` — news headlines

Symbols sourced from the preflight watchlist (top movers). Account WebSockets are per-desk and worker-owned.

### Auto-Switch (Stock ↔ Crypto)

Desk `alarm()` checks `alarm_mode` stored in Durable Object state:
- `alarm_mode = "stock"` during equity hours → 60s cascade
- `alarm_mode = "crypto"` when stock gate closed (weekends/holidays) → 45s crypto cadence
- Controlled by `CRYPTO_ENABLED` env var

## Common Issues

### Crypto Stream "invalid syntax"

**Cause**: `AlpacaMarketStreamAdapter.subscribe()` had no crypto-specific symbol validation. Crypto symbols (`BTC/USD`) fail the stock regex (`[A-Z][A-Z0-9.-]{0,19}`) because `/` isn't in the character class. Symbols silently filtered → empty set → Alpaca rejects.

**Fix**: Add `elif asset == "crypto"` branch with `/`-aware regex `[A-Z]{1,5}/[A-Z]{2,5}`.

### Worker Ingress Degraded

If a desk Worker drops its WS connection to the server, the ingress shows `gave_up: true` after 6 consecutive failures. Supervisor auto-restarts Fib Station; the WS re-establishes on reconnect.