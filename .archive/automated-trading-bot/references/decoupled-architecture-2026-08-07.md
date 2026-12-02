# Decoupled Per-Account Architecture (2026-08-07)

## Key Principles

1. **WebSocket = account events ONLY**
   - Subscribe to `trade_updates`, `order_updates` streams
   - NEVER subscribe to hardcoded symbols for market data
   - Account WS wakes agent for AI analysis on significant events (fills, partial fills, cancellations)

2. **Market data = separate sources, labeled REALTIME/DELAYED**
   - All prices carry `PriceQuote.freshness` label in both code and UI
   - Dynamic symbols only — scanner fetches top-10 gainers each cycle, prices fetched for those symbols
   - Data ladder: Moomoo OpenD (REALTIME) → Alpaca Live Data API (REALTIME, requires live key `ALPACA_LIVE_DATA_*`) → Alpha Vantage (15-min DELAYED) → yfinance (15-min DELAYED)

3. **Per-account isolation**
   - Each account has own directory: `trading/accounts/acct1/`, `trading/accounts/acct2/`
   - Dedicated `.env` per account with credentials
   - Dedicated daemons, crons, scripts, state files per account
   - Trading execution fully decoupled from Hermes gateway — gateway outage cannot stop trading

4. **Live Alpaca key for real-time data**
   - `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` = paper trading (execution)
   - `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY` = real-time market data (IEX feed)
   - Both required for full functionality

## Directory Structure

```
trading/
├── accounts/
│   ├── acct1/              # Primary account ($10K paper)
│   │   ├── .env            # Credentials
│   │   ├── state/          # Position state files
│   │   ├── logs/           # Account-specific logs
│   │   └── scripts/        # Account-specific scripts
│   └── acct2/              # Secondary account ($80K paper + crypto)
│       ├── .env
│       ├── state/
│       ├── logs/
│       └── scripts/
├── shared/                 # Broker-agnostic modules
│   ├── strategy_core.py    # 10% hard stop, 10% trail, top-5 rotation
│   ├── broker_api.py       # Alpaca REST (no WS)
│   ├── decision_log.py     # Append-only JSONL, market clock gating
│   ├── scanner.py          # Dynamic top-10 gainers
│   ├── market_data.py      # Price ladder, REALTIME/DELAYED labels
│   └── account_ws.py       # Account events only, wakes agent
├── premkt/
│   └── premkt_daemon.py    # Pre-market daemon (4-9:30 AM ET)
└── rth/
    └── rth_scalper.py      # RTH scalper (9:30 AM-4 PM ET)
```

## Session Flow

**Pre-market (4-9:30 AM ET):**
- `premkt_daemon.py` scans top-10 gainers via Moomoo OpenD
- Enters top-5 with 10% stop-limit orders (broker-side, extended_hours=True)
- Sets 10% upside price alerts
- On alert: cancel old stop, place new stop below new price
- Account WS listens for fills → wakes agent for analysis

**Regular hours (9:30 AM-4 PM ET):**
- `rth_scalper.py` scans top-10 gainers
- Enters top-5 with 10% trailing stops (broker-side)
- On 10% upside: wake agent for analysis (rotation/exit decision)
- Account WS listens for fills/stops → wakes agent

**After-hours (4-8 PM ET):**
- Same as pre-market daemon logic
- Auto-terminate at 8 PM ET

## Data Labeling Examples

```python
from shared.market_data import get_batch_prices

prices = get_batch_prices(["AAPL", "TSLA"])
for sym, quote in prices.items():
    print(f"{sym}: ${quote.price:.2f} [{quote.freshness}] ({quote.source})")
    # Output: AAPL: $225.10 [REALTIME] (moomoo)
    #         TSLA: $180.50 [DELAYED] (alphavantage)
```

## Account WebSocket Events

```python
from shared.account_ws import AccountWebSocket

def on_trade_update(event_type, data):
    """Fires on fill, partial_fill, cancelled, rejected"""
    if event_type == "fill":
        # Wake agent for analysis
        agent.wake_for_analysis(
            event="fill",
            symbol=data["symbol"],
            qty=data["qty"],
            price=data["price"]
        )

ws = AccountWebSocket(api_key, secret_key, on_event=on_trade_update)
ws.start()
```

## Why This Architecture?

1. **Fault isolation** — gateway outage doesn't stop trading
2. **Auditability** — per-account state/logs make debugging trivial
3. **Flexibility** — can run different strategies per account
4. **Compliance** — clear separation of paper vs live keys
5. **Real-time labeling** — UI can show data freshness, users know what they're looking at
