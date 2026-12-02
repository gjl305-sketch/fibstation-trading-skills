# Alpaca Dual-Key WebSocket Setup

## Problem
Alpaca paper trading accounts CANNOT stream live market data via WebSocket.
The `stream.data.alpaca.markets` endpoint requires a live (non-paper) API key.
But trade_updates (order fills/cancels) must go to the paper account's WS.

## Solution: Dual-Key WS
Use two separate key pairs:
- **Paper keys** (`ALPACA_API_KEY`/`ALPACA_SECRET_KEY`) → trade_updates WS on `paper-api.alpaca.markets/stream`
- **Live keys** (`ALPACA_LIVE_DATA_API_KEY`/`ALPACA_LIVE_DATA_SECRET_KEY`) → market data WS on `stream.data.alpaca.markets/v2/iex`

## Where It's Wired

| Layer | File | Pattern |
|-------|------|---------|
| CLI (Python) | `scripts/alpaca_ws_client.py` | LIVE keys for `market_data_stream()`, paper keys for `trade_updates_stream()` |
| CLI (JS) | `scripts/alpaca_ws_client.js` | Same dual-key pattern |
| Env vars | `api/.env` | Stores `ALPACA_LIVE_DATA_API_KEY` + `ALPACA_LIVE_DATA_SECRET_KEY` |

## Architecture Decision
Keep WS connections LOCAL — run the CLI scripts directly from the Hermes agent session.
Do NOT route WS through Cloudflare Workers or other external API layers.
The "home agent" (local Hermes session) is the single integration point.

## Local WS data key
- paper API key: PK... (from ALPACA_API_KEY)
- live WS API key: AK... (from ALPACA_LIVE_DATA_API_KEY)
- Live keys stored in api/.env with fallback to paper keys if not set

## Test the connection
```bash
cd /c/Users/germi/hermes-trading/scripts
python alpaca_ws_client.py --symbols QQQ,SPY,AAPL
# Shows: Orders: PAPER | Data: LIVE keys
```

## WebSocket Client Improvements (2026-06-06)
**`hermes-trading/scripts/alpaca_ws_client.py`** updated with three key improvements:

### 1. Crypto Endpoint Auto-Detection
- Symbols containing `/` or ending with `USD` → auto-switches to `wss://stream.data.alpaca.markets/v1beta3/crypto/us`
- Crypto endpoint returns `"connected"` auth response (not `"authenticated"`)

### 2. Mixed Symbol Splitting
- `--symbols BTC/USD,ETH/USD,QQQ,SPY` splits into parallel streams:
  - Crypto stream: BTC/USD, ETH/USD on crypto endpoint
  - Stock stream: QQQ, SPY on IEX endpoint
- Each stream authenticates independently with LIVE keys

### 3. Auth Response Handling Fixed
- Stock endpoints (IEX/SIP) return: `{"T": "success", "msg": "authenticated"}`
- Crypto endpoint returns: `{"T": "success", "msg": "connected"}`
- Client now accepts both as success: `msg in ("authenticated", "connected")`

### Usage
```bash
# Crypto + stocks mixed (auto-split)
python alpaca_ws_client.py --symbols BTC/USD,ETH/USD,SOL/USD,QQQ,SPY

# Crypto only
python alpaca_ws_client.py --symbols BTC/USD,ETH/USD,SOL/USD

# Stocks only (IEX free feed)
python alpaca_ws_client.py --symbols QQQ,SPY,AAPL
```

### Running as Background Process
```bash
# Start with env vars (dual-key)
export ALPACA_API_KEY=PK...
export ALPACA_SECRET_KEY=...
export ALPACA_PAPER_TRADE=true
export ALPACA_LIVE_DATA_API_KEY=AK...
export ALPACA_LIVE_DATA_SECRET_KEY=...
python3 -u alpaca_ws_client.py --symbols BTC/USD,ETH/USD,SOL/USD,QQQ,SPY &

# Or via Hermes terminal tool with background=true, notify_on_complete=true
```