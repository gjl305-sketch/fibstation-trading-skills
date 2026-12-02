# Crypto + Live Data Infrastructure Patterns

Patterns from the 2026-06-06 session (crypto trading bot, live WebSocket feed, sell-off detection, multi-timeframe MACD, platform-aware port binding).

## 1. CoinGecko Rate-Limiting Cache

**Problem**: CoinGecko free tier (30 req/min) returns 429 when multiple scripts hit it.

**Solution**: `scripts/coingecko_cache.py` — file-based cache with 60s TTL.

```python
from coingecko_cache import cached_get
data = cached_get("https://api.coingecko.com/api/v3/coins/markets?...", ttl=60)
```

Cache files in `/logs/` as `cg_{md5hash}.json`. TTL of 60s safe for 5-min scanners.

## 2. MACD Periods for Crypto (Adjusted)

| Asset | Timeframe | MACD | Notes |
|-------|-----------|------|-------|
| Equities | 1d candles | (12,26,9) | Standard |
| Crypto scalping | 1h candles | (12,26,9) | Faster signals |
| Crypto swing | 4h candles | (12,26,9) | Medium trend |
| Crypto long | 1d candles | (6,13,5) | Half periods |

**MTF check**: `crypto-macd-mtf.py BTC ETH SOL` — requires CoinGecko symbol-to-ID mapping.

## 3. Sell-Off Detector (1-min Position Monitor)

**Scripts**: `sell-off-detector.py` (equities), `crypto-stop-monitor.py` (crypto 24/7)

**Signals**: P&L < -5% equity / -8% crypto, flash crash >3% in 5min, MACD 3+ consecutive histogram drops, profit giveback.

**Silent**: Both output nothing when clear. Cron uses `[SILENT]` to suppress empty delivery.

## 4. WebSocket + HTTP Fallback (Alpaca)

Two approaches:

### Approach A: `live-data-feed.py` (legacy)
**Script**: `live-data-feed.py` — standalone HTTP + WS stream, simpler setup.
**Attempt order**: v2 WebSocket → v1 WebSocket → HTTP polling (30s via snapshots).

### Approach B: `alpaca_ws_client.py` (dual-key, preferred)
**Script**: `hermes-trading/scripts/alpaca_ws_client.py` — dual-key WS client with full crypto support.

Key improvements:
- **Auto-detects crypto symbols** → switches to `wss://stream.data.alpaca.markets/v1beta3/crypto/us` endpoint
- **Splits mixed symbols** → runs parallel streams: crypto on crypto endpoint, stocks on IEX/SIP
- **Fixed auth handling** → accepts both `"authenticated"` and `"connected"` as success responses
- Supports paper keys for `trade_updates` WS, live keys for `market_data` WS

**Usage**: `python alpaca_ws_client.py --symbols BTC/USD,ETH/USD,SOL/USD,QQQ,SPY`

**Limitation**: Hermes background processes die with SIGTERM on session end. Use `pythonw` + Task Scheduler for persistence.

## 5. Alpaca API Key Loading (Precedence Order)

Scripts need API keys for both trade updates (paper keys) and market data (live keys). Use this precedence order:

### Priority 1: Environment variables
```bash
ALPACA_API_KEY=... ALPACA_SECRET_KEY=... python script.py
```

### Priority 2: .env file (preferred for persistence)
Store keys in `~/.env` (Hermes root). Scripts load as fallback:
```python
import os
API_KEY = os.environ.get("ALPACA_API_KEY", "")
if not API_KEY:
    env_path = os.path.join(os.path.expanduser("~"), "AppData", "Local", "hermes", ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip('"').strip("'")
                    if k == "ALPACA_API_KEY": API_KEY = v
```

### Priority 3: config.yaml MCP section (fallback for scripts outside MCP context)
Parse `config.yaml` line-by-line for MCP server credentials:
```python
CONFIG_PATH = r"C:\Users\germi\AppData\Local\hermes\config.yaml"
with open(CONFIG_PATH) as f:
    for line in f:
        if "ALPACA_API_KEY:" in line and "PK7" in line:
            key = line.split("PK7")[0].split()[-1] + "PK7" + line.split("PK7")[1].split('"')[0].strip(" '")
        if "ALPACA_SECRET_KEY:" in line:
            secret = line.split(":")[-1].strip().strip("'\" ")
```

**SECURITY**: On shared/cloud/CI environments, never hardcode keys in files loaded into session context. On private dev machines, user preference is to hardcode directly — "bro just hardcode the keys this code live on my privat machine." No .env dance on personal machines.

## 6. Windows Port Binding (Platform Awareness)

**Problem**: `HTTPServer(("0.0.0.0", port))` fails silently on some Windows configs. Port 8765 got occupied by orphaned processes.

**Fix**:
- Use `127.0.0.1` not `0.0.0.0` on Windows HTTP servers
- Flush stdout with `-u`: `python3 -u script.py`
- Check port: `python3 -c "import socket; s=socket.socket(); r=s.connect_ex(('127.0.0.1', 8765)); print('free' if r else 'used')"`
- Kill orphans: `taskkill /F /PID $(netstat -ano | grep :8765 | awk '{print $5}' | sort -u)`

## 7. CoinGecko Symbol-to-ID Mapping

CoinGecko uses IDs ("bitcoin") not tickers ("BTC"). Maintain a lookup dict in each script that needs CoinGecko API data. Add new coins as they appear in scanner results.

## 8. Alpaca Position Symbol Normalization

**Problem**: Alpaca positions API returns crypto symbols as `ETHUSD` (no slash), but the crypto WebSocket endpoint expects `ETH/USD` format. Subscribing with `ETHUSD` causes `invalid syntax (code=400)`.

**Fix**: Normalize symbols from positions before subscribing:
```python
for p in json.loads(resp.read()):
    sym = p["symbol"]
    # Normalize crypto symbols: ETHUSD -> ETH/USD
    if sym.endswith("USD") and "/" not in sym and len(sym) > 3:
        base = sym[:-3]  # strip "USD" suffix
        sym = f"{base}/USD"
    symbols.add(sym)
```

**Detection**: WS connects + auths but immediately gets `invalid syntax (code=400)` and disconnects. Check if any symbol lacks a `/` separator.

**Verified**: Fixed in `alpaca_ws_client.py` 2026-06-06. All 10 symbols now use correct format after normalization.