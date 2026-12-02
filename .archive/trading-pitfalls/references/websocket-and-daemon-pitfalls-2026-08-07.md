# WebSocket and Daemon Pitfalls (2026-08-07)

**Session: Trading system overhaul — decoupled execution from Hermes gateway**

## WebSocket Pitfalls

### Don't conflate Account stream with Market Data stream

**Pitfall:** Subscribing to hardcoded symbols on the Account WebSocket (`wss://paper-api.alpaca.markets/stream` or `wss://api.alpaca.markets/stream`).

**Why it's wrong:** The Account stream delivers `trade_updates` and `account_updates` for ALL symbols the account trades — no symbol subscription needed. It's a broadcast channel for fills, order updates, and account changes. The Market Data stream (`wss://stream.data.alpaca.markets/v2/iex`) is the one that requires explicit symbol subscription for quotes/trades/bars.

**Correct pattern:**
```python
# Account WS: auth + listen to trade_updates (no symbol subscription)
auth_msg = {"action": "auth", "key": api_key, "secret": secret_key}
ws.send(json.dumps(auth_msg))

sub_msg = {"action": "listen", "data": {"streams": ["trade_updates", "account_updates"]}}
ws.send(json.dumps(sub_msg))

# Market Data WS: auth + subscribe to specific symbols
auth_msg = {"action": "auth", "key": api_key, "secret": secret_key}
ws.send(json.dumps(auth_msg))

sub_msg = {"action": "subscribe", "trades": ["AAPL", "TSLA"], "quotes": ["AAPL", "TSLA"]}
ws.send(json.dumps(sub_msg))
```

**When it bites:** When building trading daemons that need both account event notifications (fills) and real-time price data. The Account WS wakes the agent for analysis; the Market Data WS feeds price updates. They're separate streams with separate purposes.

**See:** `multi-broker-streaming` skill → `references/account-ws-vs-market-ws-2026-08-07.md` for full architecture.

---

## Daemon Architecture Pitfalls

### Don't use MCP in trading daemons

**Pitfall:** Building trading execution daemons that call Hermes MCP tools (e.g., `mcp__alpaca__place_order`).

**Why it's wrong:** If Hermes gateway crashes, the daemon loses its ability to trade. Trading execution must be independent of the orchestration layer.

**Correct pattern:**
```python
# WRONG: Daemon calls MCP tool
result = mcp__alpaca__place_order(symbol="AAPL", qty=100, side="buy")

# RIGHT: Daemon calls Alpaca API directly
from shared.broker_api import place_limit_buy
result = place_limit_buy(symbol="AAPL", qty=100, limit_price=150.0, 
                         api_key=api_key, secret_key=secret_key)
```

**Architecture:** Each daemon (`premkt_daemon.py`, `rth_daemon.py`, `afterhrs_daemon.py`) runs independently with:
- Its own `.env` file with Alpaca credentials
- Direct REST API calls to Alpaca (no MCP layer)
- Per-account state files in `trading/accounts/{acct1,acct2}/state/`
- Telegram notifications via `shared/notifier.py` (no Hermes dependency)

**When it bites:** When Hermes gateway crashes or restarts, trading continues uninterrupted. The daemons keep scanning, entering, and managing positions regardless of orchestration layer status.

**See:** `automated-trading-bot` skill → `references/three-daemon-architecture-2026-08-07.md` for full daemon structure.

---

### Telegram wake is passive, not active

**Pitfall:** Trying to make the daemon call back into the agent (e.g., via HTTP API) when a fill occurs.

**Why it's wrong:** Tight coupling between execution and analysis layers creates failure modes. If the agent is busy, crashed, or slow, the daemon blocks or fails.

**Correct pattern:**
```python
# Daemon sends Telegram notification (passive wake)
def _on_account_event(self, event_type: str, data: dict):
    msg = format_account_event(event_type, data)
    send_telegram_alert(self.telegram_token, self.telegram_chat_id, msg)
    # Update local state
    if event_type == "trade_update" and data.get("event") == "fill":
        self.update_position_state(data)

# Agent reads notification and decides whether to intervene (no callback)
```

**When it bites:** When you want the agent to "react" to fills in real-time. The daemon sends a Telegram message; the agent reads it and can then query position state, check decision logs, or send commands back to the daemon if needed. But the daemon never waits for the agent.

---

## Data Freshness Pitfalls

### All price data must be labeled REALTIME or DELAYED

**Pitfall:** Displaying prices without provenance metadata, or treating delayed data as realtime.

**Why it's wrong:** Different data sources have different latencies. Moomoo and Finnhub are realtime; Alpha Vantage and yfinance are 15-min delayed. Presenting delayed data as realtime leads to stale entry/exit decisions.

**Correct pattern:**
```python
@dataclass
class PriceQuote:
    symbol: str
    price: float
    freshness: str  # "REALTIME" or "DELAYED"
    source: str     # "moomoo", "alpaca_live", "finnhub", "alphavantage", "yfinance"
    timestamp: str  # ISO 8601

# UI displays: $225.10 [REALTIME] (moomoo) or $225.10 [DELAYED] (yfinance)
```

**Multi-source price ladder** (best to worst):
1. **Moomoo OpenD** — REALTIME, free, local
2. **Alpaca live data API** — REALTIME (requires live key)
3. **Finnhub** — REALTIME (free tier)
4. **Alpha Vantage** — DELAYED (free tier)
5. **yfinance** — DELAYED (free)

**When it bites:** When making trading decisions based on prices that are 15 minutes old but labeled as realtime. The user will catch this and call it out.

---

## Symbol Selection Pitfalls

### Never hardcode symbols in the pipeline

**Pitfall:** Hardcoding stock symbols in scanner, price fetcher, or account WS subscription.

**Why it's wrong:** The entire pipeline is designed to be symbol-agnostic. Scanner fetches top-10 gainers dynamically; price ladder fetches prices for whatever symbols the scanner returns; account WS delivers events for whatever symbols are traded. Hardcoding breaks this dynamic flow.

**Correct pattern:**
```python
# WRONG: Hardcoded symbols
SYMBOLS = ["AAPL", "TSLA", "NVDA"]
prices = get_batch_prices(SYMBOLS)

# RIGHT: Dynamic symbols from scanner
gainers = scan_top_gainers(top_n=10)
symbols = [g["symbol"] for g in gainers]
prices = get_batch_prices(symbols)
```

**When it bites:** When the market rotates and your hardcoded symbols are no longer in the top-10 gainers. The pipeline should adapt to market conditions, not fight them.

---

## Stop Order Pitfalls

### Use stop-limit in extended hours, trailing_stop in regular hours

**Pitfall:** Placing trailing_stop orders during pre-market or after-hours.

**Why it's wrong:** Alpaca rejects trailing_stop orders with `extended_hours=True` (HTTP 422). Only limit and stop-limit orders work in extended hours.

**Correct pattern:**
```python
from shared.decision_log import is_premarket, is_extended_hours

if is_premarket() or is_extended_hours():
    # Extended hours: use stop-limit
    stop_order = place_stop_limit_sell(
        symbol=symbol, qty=qty, stop_price=stop_price, limit_price=stop_price * 0.99,
        api_key=api_key, secret_key=secret_key, extended_hours=True
    )
else:
    # Regular hours: use trailing_stop
    stop_order = place_trailing_stop_sell(
        symbol=symbol, qty=qty, trail_percent=10.0,
        api_key=api_key, secret_key=secret_key
    )
```

**When it bites:** When the daemon tries to place a stop during pre-market and gets a 422 error. The position is left unprotected until regular hours open.

**See:** `alpaca-premarket-trading` skill for full extended-hours order rules.
