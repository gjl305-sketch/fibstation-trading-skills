# Dual-Key Alpaca WebSocket Setup

## Problem
Alpaca paper trading accounts work great for REST API calls (orders, positions, account info) at `paper-api.alpaca.markets`, but their credentials **cannot authenticate** to the live market data WebSocket at `stream.data.alpaca.markets`. You get auth failures trying to stream trades/quotes/bars with paper keys.

## Solution
Maintain **two key pairs** in the same `.env`:

| Env Var | Source | Used For |
|---------|--------|----------|
| `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` | Paper Alpaca account | Order execution, position mgmt, trade_updates WS |
| `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY` | Live Alpaca account | Market data WebSocket streaming |

## Layer 1 — CLI Scripts (`scripts/`)

### `hermes-trading/scripts/alpaca_ws_client.py`
- **Config section**: Added `LIVE_DATA_API_KEY` / `LIVE_DATA_SECRET_KEY` vars with fallback to paper keys
- **`trade_updates_stream()`**: Authenticates with `ALPACA_API_KEY` (paper) → connects to `paper-api.alpaca.markets/stream`
- **`market_data_stream()`**: Authenticates with `LIVE_DATA_API_KEY` (live) → connects to `stream.data.alpaca.markets/v2/...`
- **Banner**: Shows `Orders: PAPER` + `Data: LIVE keys` for clarity

### `hermes-trading/scripts/alpaca_ws_client.js`
- Same dual-key pattern mirrored in Node.js

## Layer 2 — API Proxy (`api/src/services/alpacaWs.ts`)

`AlpacaWsConfig` now supports optional live data keys alongside the primary key pair:

```typescript
export interface AlpacaWsConfig {
  apiKey: string;
  secretKey: string;
  paperMode?: boolean;
  liveDataApiKey?: string;   // Live keys for market data WS
  liveDataSecretKey?: string;
}
```

The `authenticate()` method auto-routes keys by stream type:

```typescript
private authenticate(): void {
  const needsLiveData = this.streamType === 'market_data' || this.streamType === 'crypto' || this.streamType === 'news';
  const useKey = needsLiveData && this.config.liveDataApiKey ? this.config.liveDataApiKey : this.config.apiKey;
  const useSecret = needsLiveData && this.config.liveDataSecretKey ? this.config.liveDataSecretKey : this.config.secretKey;

  this.alpacaWs.send(JSON.stringify({ action: 'auth', key: useKey, secret: useSecret }));
}
```

**Key routing logic:**
- `trade_updates` → uses `apiKey`/`secretKey` (paper — matches the account being traded)
- `market_data`, `crypto`, `news` → uses `liveDataApiKey`/`liveDataSecretKey` when available
- Falls back to paper keys if live keys not set (safe for local dev)

## Layer 3 — API Routes (`api/src/index.ts`)

Two WS endpoints wired to `AlpacaWsProxy`:

### `/ws/trade-updates`
- Uses paper keys only
- Connects to `wss://paper-api.alpaca.markets/stream`
- Purpose: real-time order fill/cancel/reject events

### `/ws/market-data`
- Uses paper keys for config + live keys for auth
- Falls back to `ALPACA_API_KEY` if `ALPACA_LIVE_DATA_API_KEY` not set in env
- Connects to `wss://stream.data.alpaca.markets/v2/iex`
- Purpose: live trades/quotes/bars streaming

**Env type extended:**
```typescript
type Env = {
  // ... existing fields
  ALPACA_API_KEY?: string;
  ALPACA_SECRET_KEY?: string;
  ALPACA_LIVE_DATA_API_KEY?: string;
  ALPACA_LIVE_DATA_SECRET_KEY?: string;
};
```

## Layer 4 — Frontend WS Service (`frontend/src/services/wsService.ts`)

`AlpacaWsConfig` extended with live key fields:

```typescript
interface AlpacaWsConfig {
  apiUrl: string;
  alpacaApiKey: string;
  alpacaSecretKey: string;
  alpacaLiveDataApiKey?: string;   // Live keys for market data
  alpacaLiveDataSecretKey?: string;
}
```

The `_connectMarketData()` method uses live keys when available:

```typescript
this.marketWs.onopen = () => {
  const liveKey = this.config?.alpacaLiveDataApiKey || this.config?.alpacaApiKey || '';
  const liveSecret = this.config?.alpacaLiveDataSecretKey || this.config?.alpacaSecretKey || '';
  this.marketWs?.send(JSON.stringify({ action: 'auth', key: liveKey, secret: liveSecret }));
};
```

## Full Architecture Flow

```
Browser (wsService.ts)
  ├── /ws/trade-updates → CF Worker → AlpacaWsProxy → paper-api.alpaca.markets (paper keys)
  └── /ws/market-data   → CF Worker → AlpacaWsProxy → stream.data.alpaca.markets (LIVE keys)

Standalone CLI
  └── alpaca_ws_client.py --both --symbols AAPL
        ├── trade_updates_stream() → paper-api.alpaca.markets (ALPACA_API_KEY)
        └── market_data_stream()   → stream.data.alpaca.markets (LIVE_DATA_API_KEY)
```

## Deployment

After modifying API routes, deploy the Cloudflare Worker:
```bash
cd /c/Users/germi/hermes-trading/api && npm run deploy
```

## Key Implementation Details

### Fallback Safety
```python
LIVE_DATA_API_KEY = os.environ.get("ALPACA_LIVE_DATA_API_KEY", ALPACA_API_KEY)
LIVE_DATA_SECRET_KEY = os.environ.get("ALPACA_LIVE_DATA_SECRET_KEY", ALPACA_SECRET_KEY)
```
If live keys aren't set (local dev, testing), silently falls back to paper keys.

## Verification
Run the WS client with `--both` flag to test both streams simultaneously:
```bash
cd /c/Users/germi/hermes-trading/scripts
python alpaca_ws_client.py --symbols AAPL,QQQ --both
```

Expected banner output:
```
  Orders: PAPER (paper-api or api.alpaca)
  Data:   LIVE keys (stream.data.alpaca)
```

## Free Tier Limitation (Verified 2026-07-20)

**Alpaca free paper accounts cannot use WebSocket data streaming at all.** Both live data keys and paper keys return **HTTP 404** on `wss://stream.data.alpaca.markets/v2` and `/v1`. This is NOT an auth failure — the endpoints themselves don't exist for free tier accounts. The trade_updates stream on `paper-api.alpaca.markets/stream` DOES work with paper keys.

**Working fallback**: REST API polling via `/v2/stocks/snapshots?symbols=AAPL,QQQ,SPY`. This returns real-time latest trade, quote, and daily bar data. Script: `alpaca_market_stream.py` (10s polling interval).

**Crypto symbols cannot mix with stock symbols** in `/v2/stocks/snapshots`. Symbols containing `/` (BTC/USD, ETH/USD) return HTTP 400. Filter them out before making the call. Crypto snapshot endpoint (`/v2/crypto/snapshots`) returns "endpoint not found" on paper accounts.

## Common Mistakes
1. **Using paper keys for data stream** → Auth fails with "Invalid credentials" from `stream.data.alpaca.markets`
2. **Free tier WS endpoints** → HTTP 404 regardless of key type. Not an auth issue — endpoints don't exist. Use REST polling.
3. **Mixing crypto + stock symbols in snapshots** → HTTP 400. Filter `symbols` to exclude entries containing `/` before calling `/v2/stocks/snapshots`.
4. **Using live keys for trade_updates** → Works but gives live order events, not paper — confusing
5. **Shell mangling keys in .env** → See the `automated-trading-bot` skill Pitfall: `Writing Sensitive Keys to .env`
6. **Deploying API changes without `wrangler deploy`** → New WS routes won't be available to the frontend
7. **Forgetting to set `ALPACA_LIVE_DATA_*` secrets in Cloudflare** — frontend WS auth will try paper keys and fail on `stream.data.alpaca.markets`
