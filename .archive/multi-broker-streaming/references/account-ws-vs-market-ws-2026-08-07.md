# Account WebSocket vs Market Data WebSocket (2026-08-07)

**Critical architectural distinction discovered during trading system overhaul:**

## Two Separate Streams, Two Separate Purposes

| Stream | URL | Purpose | Subscription |
|--------|-----|---------|-------------|
| **Account WS** | `wss://paper-api.alpaca.markets/stream` (paper) or `wss://api.alpaca.markets/stream` (live) | Fills, order updates, account changes | **NO symbol subscription needed** — delivers ALL account events automatically |
| **Market Data WS** | `wss://stream.data.alpaca.markets/v2/iex` | Real-time quotes, trades, bars | Requires explicit symbol subscription |

## Account WebSocket Architecture

**NEVER subscribe to hardcoded symbols on the Account WebSocket.**

The account stream delivers events for ALL symbols the account trades — no symbol subscription needed. It listens to `trade_updates` and `account_updates` streams only.

**Authentication pattern:**
```python
auth_msg = {
    "action": "auth",
    "key": api_key,
    "secret": secret_key,
}
ws.send(json.dumps(auth_msg))
```

**Subscription pattern (after auth):**
```python
sub_msg = {
    "action": "listen",
    "data": {"streams": ["trade_updates", "account_updates"]},
}
ws.send(json.dumps(sub_msg))
```

**Message processing:**
- `stream = "authorization"` → auth success/failure
- `stream = "listening"` → subscription confirmed
- `stream = "trade_updates"` → fill, partial_fill, canceled, rejected events
- `stream = "account_updates"` → equity, buying_power changes

## Agent Wake Pattern

**Account WS wakes the agent for AI analysis and intervention.**

When fills, partial fills, or rejections fire, the handler sends a Telegram notification with formatted event data. This enables the agent to analyze and intervene without polling.

**Implementation pattern:**
```python
def _on_account_event(self, event_type: str, data: dict[str, Any]):
    """Handle account events — send Telegram alerts."""
    # Send Telegram notification for all account events
    msg = format_account_event(event_type, data)
    send_telegram_alert(self.telegram_token, self.telegram_chat_id, msg)
    
    # Update position state on fill
    if event_type == "trade_update":
        event = data.get("event", "")
        filled_symbol = data.get("symbol", "")
        if event == "fill" and filled_symbol in self.positions:
            fill_price = float(data.get("price", 0))
            if fill_price > 0:
                self.positions[filled_symbol]["entry_price"] = fill_price
                self.positions[filled_symbol]["fill_time"] = datetime.now().isoformat()
                self.save_state()

def _wake_agent_for_analysis(self, event_type: str, reason: str, data: dict[str, Any]):
    """Wake agent for AI analysis via Telegram notification."""
    msg = f"🤖 AGENT WAKE\n\nEvent: {event_type}\nReason: {reason}\n"
    if "symbol" in data:
        msg += f"Symbol: {data['symbol']}\n"
    if "price" in data:
        msg += f"Price: ${data['price']:.2f}\n"
    msg += "\nReview and intervene as needed."
    send_telegram_alert(self.telegram_token, self.telegram_chat_id, msg)
```

**Key insight:** The agent wake is passive (Telegram notification), not active (no API call to agent). The agent sees the notification and can then query position state, check decision logs, or send commands back to the daemon if needed.

## Data Freshness Labeling

**ALL price data must be labeled REALTIME or DELAYED in both code AND UI.**

The `PriceQuote` dataclass in `trading/shared/market_data.py` carries:
- `freshness`: "REALTIME" or "DELAYED"
- `source`: "moomoo", "alpaca_live", "finnhub", "alphavantage", "yfinance"

Every price fetch returns this metadata. UI components must display the label:
```
$225.10 [REALTIME] (moomoo)
$225.10 [DELAYED] (yfinance)
```

**Multi-source price ladder** (best to worst):
1. **Moomoo OpenD** — REALTIME, free, local (pre-market + RTH)
2. **Alpaca live data API** — REALTIME (requires live key: `ALPACA_LIVE_DATA_*`)
3. **Finnhub** — REALTIME for US stocks (free tier)
4. **Alpha Vantage** — 15-min DELAYED on free tier
5. **yfinance** — 15-min DELAYED, free

**Never hardcode symbols for price fetching.** Always fetch dynamically from the scanner's current top-10.

## Daemon Architecture (3 Daemons)

| Daemon | Hours (ET) | Stop Type | Scanner |
|--------|-----------|-----------|---------|
| **premkt_daemon.py** | 4 AM - 9:30 AM | stop-limit (extended_hours=True) | Moomoo pre-market rank |
| **rth_daemon.py** | 9:30 AM - 4 PM | trailing_stop (10%) | TradingView top-10 |
| **afterhrs_daemon.py** | 4 PM - 8 PM | stop-limit (extended_hours=True) | TradingView top-10 |

**All daemons share:**
- `shared/market_data.py` — price ladder with REALTIME/DELAYED labels
- `shared/account_ws.py` — account event stream, no symbol subscription
- `shared/scanner.py` — dynamic top-10 gainers (no hardcoded symbols)
- `shared/strategy_core.py` — 10% hard stop, 10% upside alert, top-5 rotation logic

**Cron schedule:**
```
0 4 * * 1-5    python trading/accounts/launch_daemon.py --account acct1 --daemon premkt
25 9 * * 1-5   python trading/accounts/launch_daemon.py --account acct1 --daemon rth
0 16 * * 1-5   python trading/accounts/launch_daemon.py --account acct1 --daemon afterhrs
```

## Key Lessons

1. **Account WS ≠ Market Data WS.** Confusing these leads to subscribing to hardcoded symbols on the wrong stream, which breaks the dynamic top-10 architecture.

2. **Data freshness must be explicit.** Every price quote carries provenance metadata. UI must display it. Never present delayed data as realtime.

3. **Agent wake is passive.** The daemon sends Telegram notifications; the agent reads them and decides whether to intervene. This avoids tight coupling between execution and analysis layers.

4. **No hardcoded symbols anywhere.** Scanner fetches top-10 dynamically. Price ladder fetches prices for whatever symbols the scanner returns. Account WS delivers events for whatever symbols are traded. The entire pipeline is symbol-agnostic.
