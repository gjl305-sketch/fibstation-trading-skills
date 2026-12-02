# Alpaca Crypto REST API Fallback & Gotchas

## When to Use
When `mcp_alpaca_*` MCP tools are unreachable (auto-retry cooldown active), fall back to direct REST API calls via `curl` or Python `urllib`.

## Config Location
```
/c/Users/germi/AppData/Local/hermes/config.yaml
```
Extract credentials:
```bash
API_KEY=$(grep ALPACA_API_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')
SECRET=$(grep ALPACA_SECRET_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')
```

## Symbol Format Gotcha (Session 2026-06-06)

Different Alpaca endpoints use different symbol formats. Mixing them up causes silent failures.

### Bars Endpoint (v1beta3) — REQUIRES slash
```
GET /v1beta3/crypto/us/bars?symbols=BTC%2FUSD&timeframe=1Hour&limit=50
```
- Symbol format: `BTC/USD` (slash-separated)
- URL-encode the slash: `BTC%2FUSD`
- Error if wrong format: `"invalid symbol: BTCUSD does not match ^[A-Z]+x?/[A-Z]+$"`

### Asset Lookup — REQUIRES no slash
```
GET /v1/assets/BTCUSD
```
- Symbol format: `BTCUSD` (no slash)
- 404 if wrong format

### Orders — REQUIRES no slash
```
POST /v2/orders  body: {"symbol":"BTCUSD", "side":"buy", ...}
```
- Symbol format: `BTCUSD` (no slash)

### Position Queries
```
GET /v2/positions
GET /v2/positions/BTCUSD
```
- Returns all crypto positions (asset_class: "crypto")
- Position `symbol` field uses no-slash format: `ETHUSD`, `BTCUSD`

### Latest Quotes Endpoint (v1beta3) — RETURNS ARRAY PER SYMBOL
```
GET /v1beta3/crypto/us/quotes?symbols=BTC%2FUSD
```
- **Response format**: `{"quotes": {"BTC/USD": [{quote1}, {quote2}, ...]}}` — quotes is a dict mapping symbol -> array of quotes (multiple venues/aggregated)
- **Use the LAST element** for most recent quote: `quotes[symbol][-1]`
- Each quote: `ap` (ask price), `bp` (bid price), `as` (ask size), `bs` (bid size), `t` (timestamp)
- Spread = `(ap - bp) / bp * 100`
- Mid = `(ap + bp) / 2`

## Key Endpoints

| Action | Method | URL | Format |
|--------|--------|-----|--------|
| List positions | GET | `/v2/positions` | — |
| Get position | GET | `/v2/positions/{symbol}` | no-slash |
| List orders | GET | `/v2/orders?status=open` | — |
| Place order | POST | `/v2/orders` | no-slash in body |
| Cancel order | DELETE | `/v2/orders/{id}` | — |
| Account info | GET | `/v2/account` | — |
| Crypto bars | GET | `/v1beta3/crypto/us/bars?symbols=...` | slash |
| Latest quotes | GET | `/v1beta3/crypto/us/quotes?symbols=...` | slash (returns array) |
| Check asset | GET | `/v1/assets/{symbol}` | no-slash |

## Data Freshness Warning (Session 2026-06-08)

The Alpaca crypto **bars endpoint returns delayed data** — in testing, 1Hour bars were ~48 hours behind real-time (bars through Jun 6 vs live quotes Jun 8). The **quotes endpoint is real-time**.

For high-frequency strategies (15-min scans), **always use quotes for current price/level-2 data**. Bars are only usable for MACD/indicator computation on historical context, not for entry timing.

**Workaround for fresh MACD**: Consider using TradingView WebSocket (vision-scanner) for real-time MACD, or accept delayed bars with wider stops.

## Python MACD Computation from Alpaca Bars

```python
import json, urllib.request

def ema(arr, p):
    k = 2/(p+1)
    r = [arr[0]]
    for i in range(1, len(arr)):
        r.append(arr[i]*k + r[-1]*(1-k))
    return r

# Fetch 50 hourly bars (need ≥26 for MACD)
url = "https://data.alpaca.markets/v1beta3/crypto/us/bars?symbols=ETH%2FUSD&timeframe=1Hour&limit=50"
bars = data["bars"]["ETH/USD"]  # response key uses slash format

closes = [b["c"] for b in bars]
e12 = ema(closes, 12)
e26 = ema(closes, 26)
macd_line = [e12[i]-e26[i] for i in range(len(e12))]
signal = ema(macd_line, 9)
histogram = [macd_line[i]-signal[i] for i in range(len(macd_line))]

# Check bullish signal
bullish = macd_line[-1] > signal[-1]
hist_rising = histogram[-1] > histogram[-2] > histogram[-3]  # 2+ consecutive
```

## Credential Loading for Cron Scripts (Session 2026-06-08)

**Critical fix**: The `crypto-stop-monitor.py` script (and any `no_agent=True` cron script) must load credentials from **environment variables first**, then fall back to config.yaml. The session snapshot sets `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` in the environment — these are NOT in config.yaml.

```python
# WRONG — only reads config.yaml (empty for cron env)
def load_creds():
    with open(os.path.join(HERMES_HOME, "config.yaml")) as f:
        for line in f:
            if "ALPACA_API_KEY:" in line: ...

# CORRECT — env vars first (session snapshot), then config.yaml fallback
def load_creds():
    key = os.getenv("ALPACA_API_KEY")
    secret = os.getenv("ALPACA_SECRET_KEY")
    if not key or not secret:
        # Fallback: try config.yaml (for agent-driven jobs)
        with open(os.path.join(HERMES_HOME, "config.yaml")) as f:
            for line in f:
                if "ALPACA_API_KEY:" in line and "PK7" in line:
                    try:
                        key = line.split('PK7')[0].split()[-1] + 'PK7' + line.split('PK7')[1].split('"')[0].strip(" '")
                    except: pass
                if "ALPACA_SECRET_KEY:" in line:
                    try:
                        secret = line.split(':')[-1].strip().strip("'\" ")
                    except: pass
    return key, secret
```

This pattern applies to ALL `no_agent=True` cron scripts that call Alpaca REST API directly: `sell-off-detector.py`, `crypto-stop-monitor.py`, `live-data-feed.py`, `fast-crypto-scanner.py`, etc.

## Verified Tradable Crypto Pairs (2026-06-06)

BTCUSD, ETHUSD, SOLUSD, AVAXUSD, DOGEUSD, LINKUSD, DOTUSD, ADAUSD, XRPUSD — all `tradable=True`.
MATICUSD — `tradable=False` (delisted or renamed).
TONUSDC — not found as a standard pair.
