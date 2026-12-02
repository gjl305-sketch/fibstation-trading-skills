# Decoupled Trading Architecture (2026-08-06)

## MANDATORY PRINCIPLE
**Trading execution MUST be fully decoupled from the Hermes gateway.** A Hermes outage cannot stop trading. This was a user directive — non-negotiable.

## Architecture Overview

```
trading/
├── __init__.py
├── shared/                    # Shared kernel — no gateway dependency
│   ├── __init__.py
│   ├── strategy_core.py       # Germ-strategy rules (single source of truth)
│   ├── broker_api.py          # Alpaca REST adapter (direct urllib, no MCP)
│   ├── decision_log.py        # Append-only JSONL logger
│   └── scanner.py             # Moomoo pre-market + TradingView RTH
├── accounts/
│   ├── acct1/                 # Primary Alpaca paper account ($10K stocks)
│   │   ├── .env               # ALPACA_API_KEY + ALPACA_SECRET_KEY
│   │   ├── state/             # rth_state.json, premkt_state.json
│   │   ├── logs/              # Account-specific decision logs
│   │   ├── daemons/           # Long-lived processes
│   │   ├── crons/             # Account-specific cron configs
│   │   └── scripts/           # Account-specific overrides
│   ├── acct2/                 # Secondary Alpaca ($80K stocks+crypto)
│   │   └── (same structure)
│   └── moomoo/                # Moomoo paper ($1M+ SIMULATE)
│       └── (same structure)
├── premkt/
│   └── premkt_daemon.py       # WebSocket-driven extended-hours daemon
├── rth/
│   └── rth_scalper.py         # Cron-based regular-hours scalper
├── bridge/
│   └── overseer_bridge.py     # Syncs logs → hermes-trading profile
└── logs/
    └── decision_log.jsonl     # Aggregated across all accounts
```

## Decoupling Rules

1. **No MCP dependency** — Scripts use `urllib.request` directly to Alpaca REST API
2. **No Hermes gateway dependency** — Each account loads its own `.env` credentials
3. **No shared state between accounts** — Each has isolated `state/` and `logs/`
4. **Direct broker calls** — `broker_api.py` wraps Alpaca REST, no abstraction layer
5. **Import path** — Scripts do `sys.path.insert(0, str(TRADING_DIR))` then `from shared.xxx import ...`

## Execution Phases

### Phase 1: Pre-Market Daemon (4 AM - 9:30 AM ET)
- Long-lived process per account (`premkt_daemon.py`)
- Uses Moomoo `get_us_pre_market_rank` for live pre-market data
- On entry: broker-side 10% stop-limit order (Alpaca blocks trailing stops in extended hours)
- Places 10% upside price alert
- When upside alert fires: cancel old stop → new 10% stop below new price → new 10% upside alert
- Auto-terminates at 9:30 AM ET market open

### Phase 2: RTH Scalper (9:30 AM - 4 PM ET)
- Cron-based, runs every minute per account (`rth_scalper.py`)
- Uses TradingView screener for live gainers
- Top 5 = core positions, 6-10 = watchlist
- Broker-side 10% trailing stop during RTH
- Rotation: fall out of top 5 → market sell → buy new entrant
- EOD flatten at 3:50 PM ET

### Phase 3: After-Hours (4 PM - 8 PM ET)
- Daemon resumes for extended hours management
- Same logic as pre-market but with after-hours data sources

### Phase 4: Overseer Bridge (every 5 min)
- `overseer_bridge.py` syncs decision logs from all accounts
- Copies state files to hermes-trading profile
- Sends Telegram alerts for significant events
- Keeps observability centralized WITHOUT coupling execution

## Credential Isolation

Each account has its own `.env`:
```
# trading/accounts/acct1/.env
ALPACA_API_KEY=PK...
ALPACA_SECRET_KEY=...
TELEGRAM_BOT_TOKEN=...
```

The shared kernel (`broker_api.py`, `scanner.py`) takes credentials as explicit parameters — never reads from a global config.

## Dynamic Stop Repositioning (Pre-Market Technique)

In extended hours, Alpaca rejects trailing stops (422 error). The pre-market daemon uses:
1. **Stop-limit order** at 10% below entry (with `extended_hours=True`)
2. **10% upside price alert** via WebSocket subscription
3. When alert fires: cancel old stop → place new stop-limit at 10% below new price → set new 10% upside alert
4. This creates a ratcheting stop that only moves UP, never down

```python
# On upside alert trigger:
alpaca_cancel_all_for_symbol(symbol, api_key, secret_key)
new_stop = current_price * 0.90  # 10% below current
place_stop_limit_sell(symbol, qty, new_stop, new_stop * 0.99, api_key, secret_key, extended_hours=True)
new_alert = current_price * 1.10  # 10% above current
positions[symbol]["alert_price"] = new_alert
```

## Cron Configuration

Cron jobs are defined in `profiles/default/cron/`:
- `trading_daemons.json` — launches pre-market/after-hours daemons at 4 AM and 4 PM ET
- `trading_rth.json` — runs RTH scalper every minute 9 AM - 3:59 PM ET
- `overseer_bridge.json` — syncs data every 5 minutes

## Migration from Old Architecture

The old `scripts/` directory at `trading-system-overhaul-2026-07-23/scripts/` contains the legacy coupled system. The new `trading/` package replaces it. Old scripts are archived in `trading/archive_unused/` — do not delete (preservation policy).

## What Was Stripped

Removed from the old system:
- All Hermes gateway dependencies in trading scripts
- MCP server abstraction for broker calls
- CopilotKit integration in execution path
- Fib Station dependency for market data
- Cross-profile state sharing
- Ruflo pattern filter in entry decisions (kept for post-trade learning only)
- All hardcoded ticker symbols
- Retired strategy parameters (ATR stops, ratchets, scale-outs, profit targets)
