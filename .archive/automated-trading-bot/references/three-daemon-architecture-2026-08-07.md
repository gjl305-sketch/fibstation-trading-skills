# Three-Daemon Trading Architecture (2026-08-07)

**Session: Trading system overhaul — decoupled execution from Hermes gateway**

## Architecture Overview

The trading system runs three independent daemons, each handling a specific market phase:

| Daemon | Hours (ET) | Stop Type | Scanner | Purpose |
|--------|-----------|-----------|---------|---------|
| **premkt_daemon.py** | 4 AM - 9:30 AM | stop-limit (extended_hours=True) | Moomoo pre-market rank | Pre-market momentum entries |
| **rth_daemon.py** | 9:30 AM - 4 PM | trailing_stop (10%) | TradingView top-10 | Regular hours scalping |
| **afterhrs_daemon.py** | 4 PM - 8 PM | stop-limit (extended_hours=True) | TradingView top-10 | After-hours continuation |

## Key Design Principles

### 1. Decoupled Execution
**Daemons run independently of Hermes gateway.** If Hermes crashes, trading continues. Each daemon:
- Loads its own credentials from `trading/accounts/{acct1,acct2}/.env`
- Connects directly to Alpaca API (no MCP layer)
- Logs to its own state file in `trading/accounts/{acct1,acct2}/state/`
- Sends Telegram alerts via `shared/notifier.py`

### 2. Dynamic Symbol Selection
**No hardcoded symbols anywhere in the pipeline:**
- Scanner fetches top-10 gainers dynamically every cycle
- Price ladder fetches prices for whatever symbols the scanner returns
- Account WebSocket delivers events for whatever symbols are traded
- Strategy logic operates on "top-5" regardless of which symbols those are

### 3. Data Freshness Labeling
**All price data carries provenance metadata:**
```python
@dataclass
class PriceQuote:
    symbol: str
    price: float
    freshness: str  # "REALTIME" or "DELAYED"
    source: str     # "moomoo", "alpaca_live", "finnhub", "alphavantage", "yfinance"
    timestamp: str  # ISO 8601
```

UI must display: `$225.10 [REALTIME] (moomoo)` or `$225.10 [DELAYED] (yfinance)`

### 4. Account WebSocket for Agent Wake
**Account WS (not Market Data WS) wakes the agent:**
- Listens to `trade_updates` and `account_updates` streams
- No symbol subscription needed — delivers all account events automatically
- Sends Telegram notification on fills, partial fills, rejections
- Agent reads notification and decides whether to intervene (passive wake)

## Cron Schedule

```cron
# Account 1
0 4 * * 1-5    python trading/accounts/launch_daemon.py --account acct1 --daemon premkt
25 9 * * 1-5   python trading/accounts/launch_daemon.py --account acct1 --daemon rth
0 16 * * 1-5   python trading/accounts/launch_daemon.py --account acct1 --daemon afterhrs

# Account 2
0 4 * * 1-5    python trading/accounts/launch_daemon.py --account acct2 --daemon premkt
25 9 * * 1-5   python trading/accounts/launch_daemon.py --account acct2 --daemon rth
0 16 * * 1-5   python trading/accounts/launch_daemon.py --account acct2 --daemon afterhrs
```

**Note:** RTH daemon starts at 9:25 AM (5 min early) to initialize scanner and price ladder before market open.

## Shared Modules

All daemons import from `trading/shared/`:

| Module | Purpose |
|--------|---------|
| `strategy_core.py` | 10% hard stop, 10% upside alert, top-5 rotation logic |
| `broker_api.py` | Alpaca REST API wrappers (no WebSocket) |
| `account_ws.py` | Account event stream handler, Telegram wake |
| `market_data.py` | Multi-source price ladder with REALTIME/DELAYED labels |
| `scanner.py` | Dynamic top-10 gainers (Moomoo pre-market, TradingView RTH) |
| `decision_log.py` | Append-only JSONL log with market clock gating |
| `notifier.py` | Telegram alert formatting and delivery |

## Per-Account Structure

```
trading/accounts/
├── acct1/
│   ├── .env                      # ALPACA_API_KEY, ALPACA_SECRET_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
│   ├── launch_daemon.py          # Daemon launcher (handles all three daemons)
│   └── state/
│       ├── premkt_state.json
│       ├── rth_state.json
│       └── afterhrs_state.json
├── acct2/
│   └── (same structure)
```

## Strategy Rules (All Daemons)

1. **Entry:** Buy top-5 gainers if not already held
2. **Stop:** Place 10% hard stop immediately after fill
   - Pre-market/after-hours: stop-limit order (extended_hours=True)
   - Regular hours: trailing_stop order (10%)
3. **Upside Alert:** Set 10% upside price alert
4. **Alert Trigger:** When upside alert fires:
   - Cancel old stop
   - Place new 10% stop below new price
   - Set new 10% upside alert
5. **Rotation:** If held stock falls out of top-5, wake agent for rotation decision
6. **EOD:** Flatten all positions at 3:50 PM ET (RTH daemon only)

## Lessons Learned

1. **Don't conflate Account WS with Market Data WS.** They serve different purposes and have different subscription models.

2. **Daemon independence is critical.** Trading must continue even if Hermes gateway crashes. Direct API calls, no MCP layer.

3. **Telegram wake is passive, not active.** Daemon sends notification; agent reads and decides. This avoids tight coupling.

4. **State files must be per-account, per-daemon.** Avoids race conditions and makes debugging easier.

5. **Scanner must be dynamic.** Hardcoded symbols break the entire pipeline. Top-10 gainers change daily.
