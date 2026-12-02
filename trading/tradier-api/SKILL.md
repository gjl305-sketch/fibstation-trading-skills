---
name: tradier-api
category: trading
description: Integration with Tradier Brokerage API for market data, quotes, historical data, options chains (with ORATS greeks/IV), trading, account management, and WebSocket streaming.
---

# Tradier API Integration Skill

## Description
Connects to the Tradier Brokerage API (`https://api.tradier.com/v1/`) for:
- Real-time quotes (equities, options, ETFs)
- Historical daily/minute bars
- Options chains with IV/Greeks (courtesy of ORATS)
- Account balances, positions, orders, history
- Equity and multi‑leg option trading (OTO, OCO, OTOCO)
- WebSocket streaming for real-time trades, quotes, and account events

Account is connected but has `$0 balance` — use for **data only**; execute trades through Alpaca until funded.

## Prerequisites
- Tradier Brokerage account with active API token
- Set environment variable `TRADIER_TOKEN=<token>` and `TRADIER_ACCOUNT_ID=<account>` in `.env` or system env
- MCP server: `lyzetam/mcp-tradier` installed via `uv tool install` (provides 16 MCP tools)

### MCP Server Configuration (uvx — lyzetam/mcp-tradier)

Installed from GitHub (`lyzetam/mcp-tradier`). Provides 16 MCP stdio tools covering market data, account info, orders, and watchlists.

```yaml
# In profile config.yaml under mcp_servers:
tradier:
  command: uvx
  args:
    - mcp-tradier
  enabled: true
  env:
    TRADIER_TOKEN: <your_token>
    TRADIER_ACCOUNT_ID: <your_account_id>
```

**Installation:**
```bash
cd /tmp && git clone --depth 1 https://github.com/lyzetam/mcp-tradier.git
cd /tmp/mcp-tradier && uv tool install .
# Now available globally as `mcp-tradier`
```

**Cross-profile deployment** — install to all 6 profiles at once:
```python
import yaml, os
cfg_block = {
    'command': 'uvx', 'args': ['mcp-tradier'], 'enabled': True,
    'env': {'TRADIER_TOKEN': '<token>', 'TRADIER_ACCOUNT_ID': '<account_id>'}
}
for p in ['default','hermes-trading','cloudforge','alpaca-crypto','jarvis','moomoo']:
    path = f'C:/Users/germi/AppData/Local/hermes/config.yaml' if p=='default' else f'C:/Users/germi/AppData/Local/hermes/profiles/{p}/config.yaml'
    c = yaml.safe_load(open(path)) or {}
    c.setdefault('mcp_servers', {})['tradier'] = cfg_block
    yaml.dump(c, open(path,'w'), default_flow_style=False, sort_keys=False)
```

**MCP Tools Available:**
- Market Data: `get_quotes`, `get_option_chain`, `get_option_expirations`, `get_historical_prices`, `search_symbols`
- Account: `get_account_balance`, `get_positions`, `get_orders`, `get_order`
- Orders: `place_equity_order`, `place_option_order`, `cancel_order`, `modify_order`
- Watchlists: `get_watchlists`, `create_watchlist`, `add_to_watchlist`

## Quick Reference — Common API Calls

### Get a Quote
```bash
curl -s -X GET "https://api.tradier.com/v1/markets/quotes?symbols=QQQ,AAPL&greeks=false" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Get Historical Daily Bars
```bash
curl -s -X GET "https://api.tradier.com/v1/markets/history?symbol=QQQ&interval=daily&start=2026-04-01&end=2026-06-05" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Get Historical Minute Bars (for intraday)
```bash
curl -s -X GET "https://api.tradier.com/v1/markets/timesales?symbol=QQQ&interval=5min&start=2026-06-05 09:30&end=2026-06-05 16:00" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Get Options Chain (with ORATS Greeks/IV)
```bash
curl -s -X GET "https://api.tradier.com/v1/markets/options/chains?symbol=QQQ&expiration=2026-06-19&greeks=true" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Get Options Expirations
```bash
curl -s -X GET "https://api.tradier.com/v1/markets/options/expirations?symbol=QQQ" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Search / Lookup Symbol
```bash
curl -s -X GET "https://api.tradier.com/v1/markets/lookup?q=VERU" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Account Balances
```bash
curl -s -X GET "https://api.tradier.com/v1/accounts/VA80592611/balances" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Account Positions
```bash
curl -s -X GET "https://api.tradier.com/v1/accounts/VA80592611/positions" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Account Orders (today)
```bash
curl -s -X GET "https://api.tradier.com/v1/accounts/VA80592611/orders" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```

### Place an Order (preview first)
```bash
# Preview:
curl -s -X POST "https://api.tradier.com/v1/accounts/VA80592611/orders/preview" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json" \
  -d "class=equity&symbol=AAPL&side=buy&quantity=100&type=limit&duration=day&price=310.00"

# Execute:
curl -s -X POST "https://api.tradier.com/v1/accounts/VA80592611/orders" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json" \
  -d "class=equity&symbol=AAPL&side=buy&quantity=100&type=limit&duration=day&price=310.00"
```

### Cancel / Modify Order
```bash
# Cancel:
curl -s -X DELETE "https://api.tradier.com/v1/accounts/VA80592611/orders/<ORDER_ID>" \
  -H "Authorization: Bearer $TRADIER_TOKEN"

# Change:
curl -s -X PUT "https://api.tradier.com/v1/accounts/VA80592611/orders/<ORDER_ID>" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json" \
  -d "type=limit&duration=day&price=315.00"
```

## Streaming (Two Modes: WebSocket + SSE)

### Option A: SSE Streaming (Recommended — easier, lower latency)
```bash
curl -s -N "https://stream.tradier.com/v1/markets/events?token=$TRADIER_TOKEN&symbols=QQQ,SPY,AAPL&events=trade,quote"
```
Returns SSE events for trade and quote data. Each event is a JSON line prefixed with `event: ...\ndata: ...\n\n`.
Python implementation (in `multi_broker_stream.py`):
```python
import sseclient, requests
resp = requests.get("https://stream.tradier.com/v1/markets/events",
    params={"token": token, "symbols": "QQQ,SPY", "events": "trade,quote"},
    headers={"Accept": "text/event-stream"}, stream=True)
client = sseclient.SSEClient(resp)
for event in client.events():
    print(event.data)  # each event is a JSON quote/trade
```

### Option B: WebSocket (Legacy)
### Create Market Session
```bash
SESSION=$(curl -s -X POST "https://api.tradier.com/v1/accounts/VA80592611/sessions/create" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json")
echo $SESSION  # Get sessionId field
```

### Connect via wscat
```bash
# Stream quotes: {"symbols":["QQQ","SPY"],"sessionid":"<from_above>","line":true}
wscat -c "wss://ws.tradier.com/v1/streaming?token=$TRADIER_TOKEN"
# Then send: {"symbols":["QQQ","SPY"],"sessionid":"<sessionId>","line":true}
```

## Combined Data Pipeline (Tradier + Alpaca)

Script: `C:\Users\germi\AppData\Local\hermes\scripts\tradier-data-pipeline.sh`

```bash
#!/bin/bash
# Fetch quotes + history from Tradier, MACD from Alpaca bars, output JSON summary
TRADIER_TOKEN=$(cat ~/hermes-tradier.sh | grep TRADIER_TOKEN | cut -d= -f2)

# 1) Tradier quotes for watchlist
curl -s "https://api.tradier.com/v1/markets/quotes?symbols=QQQ,SPY,AAPL&greeks=false" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json" | python -c "
import json,sys
data = json.load(sys.stdin)
for q in data['quotes']['quote']:
    print(f\"{q['symbol']} ${q['last']} ({q['change_percentage']:.2f}%) vol={q['volume']:,}\")
"

# 2) Tradier options chain (next weekly)
echo "=== Options (next expiry) ==="
curl -s "https://api.tradier.com/v1/markets/options/chains?symbol=QQQ&expiration=2026-06-12&greeks=true" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json" | python -c "
import json,sys
data = json.load(sys.stdin)
for opt in data.get('options',{}).get('option',[])[:5]:
    print(f\"  {opt['description']} last={opt['last']} IV={opt.get('greeks',{}).get('mid_iv','N/A')}\")
"
```

## ORATS Options Data
Tradier includes ORATS (https://orats.com/data-api) Greeks and IV data in its options chain responses. The `greeks=true` parameter returns:
- `mid_iv` — Implied Volatility
- `delta`, `gamma`, `theta`, `vega`, `rho`
- Option sensitivity metrics

For deeper options analysis, check ORATS directly at `https://orats.com/data-api`.

### Crypto Quotes
Tradier covers major crypto pairs via the same quotes endpoint. Use the same Bearer token:
```bash
curl -s "https://api.tradier.com/v1/markets/quotes?symbols=BTC/USD,ETH/USD,SOL/USD&greeks=false" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```
Returns bid, ask, last, volume for crypto — useful as a secondary data source when CoinGecko is rate-limited.

## MSYS Quoting Fix (Windows)
When running curl on Windows (MSYS/bash), double-quoted headers with backslash continuation MERGE the next line into the quote:
```bash
# WRONG — the \ continues the double-quoted string
curl -H "Authorization: Bearer $TRADIER_TOKEN \
  -H "Accept: application/json"
```
**Fix**: Close the quote before the backslash:
```bash
# CORRECT
curl -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```
**Better**: Use Python's `urllib` which avoids shell quoting entirely:
```python
import urllib.request, json
req = urllib.request.Request("https://api.tradier.com/v1/markets/quotes?symbols=QQQ")
req.add_header("Authorization", f"Bearer {token}")
req.add_header("Accept", "application/json")
data = json.load(urllib.request.urlopen(req))
```

## Verification Steps
1. Run a quote call: `curl -s "https://api.tradier.com/v1/markets/quotes?symbols=QQQ" -H "Authorization: Bearer $TRADIER_TOKEN" -H "Accept: application/json"` — should return `last`, `volume`, `bid`, `ask`
2. Test crypto quotes: `curl -s "https://api.tradier.com/v1/markets/quotes?symbols=BTC/USD" -H "Authorization: Bearer $TRADIER_TOKEN" -H "Accept: application/json"` — should return BTC quote
3. Check account profile: should return account details
4. Test history endpoint: should return OHLCV array
5. Test options chain: should return contracts with greeks (if `greeks=true`)

## Pitfalls
- **Rate Limiting**: Tradier enforces per‑second rate limits. Batch requests where possible.
- **Sandbox**: Use `https://sandbox.tradier.com/v1/` for paper trading without real money.
- **Token expiry**: API tokens are long-lived but can be revoked. Keep the token secure.
- **Account zero**: The Tradier account (VA80592611) currently has $0 balance — do NOT attempt live trading until it is funded. Use Alpaca for execution.
- **`tradier-mcp-server`**: Previously no binary existed. Now available via `uvx mcp-tradier` (lyzetam/mcp-tradier, installed from GitHub). The old `tradier_mcp_bridge.py` in scripts/ is deprecated and should NOT be configured in mcp_servers (use the `uvx` entry instead).
- **CORS**: If calling from a browser, Tradier API may not set CORS headers. Use a server‑side proxy or curl from the terminal.
- **Curl quoting on MSYS/Windows**: Double-quote continuation across `\\` line breaks does NOT work as expected. See `references/curl-quoting-msys.md` for the fix and Python alternatives.

## References
- Full API docs: https://docs.tradier.com/docs/getting-started.md
- Market data endpoints: https://docs.tradier.com/docs/market-data.md
- Trading: https://docs.tradier.com/docs/trading.md
- Streaming: https://docs.tradier.com/docs/streaming-data.md
- Options (ORATS): https://docs.tradier.com/docs/quotes.md
- ORATS Data API: https://orats.com/data-api
- `references/curl-quoting-msys.md` — MSYS curl quoting fix
- `references/tradier-token-failure-2026-06-08.md` — Token placeholder causing 401 on options chain
- `references/tradier-token-failure-2026-06-09.md` — **Placeholder token disables MACD filter for all small caps (this session)**