# CoinGecko Crypto + Rate-Limit Cache Patterns

## CoinGecko API (Free Tier)

- **Endpoint**: `https://api.coingecko.com/api/v3/coins/markets`
- **Rate limit**: ~30 req/min free tier
- **Params**: `vs_currency=usd&order=volume_desc&per_page=250&sparkline=true&price_change_percentage=1h,24h`
- **Returns**: symbol, price, 1h/24h change %, volume, market cap, 7-day sparkline prices (for MACD)

## Rate-Limit Cache Pattern

CoinGecko's 30 req/min free tier is easily hit by multiple cron jobs. Use a file-based cache:

**`scripts/coingecko_cache.py`:**
```python
import json, os, time, hashlib
CACHE_DIR = ".../logs"
def cached_get(url, ttl=60, timeout=15):
    cache_file = f"{CACHE_DIR}/cg_{hashlib.md5(url.encode()).hexdigest()[:16]}.json"
    if os.path.exists(cache_file) and (time.time() - os.path.getmtime(cache_file)) < ttl:
        return json.load(open(cache_file))
    import urllib.request
    req = urllib.request.Request(url, headers={"Accept":"application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
    json.dump(data, open(cache_file, "w"))
    return data
```

**Usage in any crypto script:**
```python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coingecko_cache import cached_get
coins = cached_get(COINGECKO_URL, ttl=60)  # 60-second cache
```

## Crypto MACD Computation

Crypto is 24/7 — use shorter EMA periods than equities:

| Timeframe | EMA Periods | Use Case |
|-----------|-------------|----------|
| 1h candles | MACD(12,26,9) | Short-term scalping, 1-4h holds |
| 4h candles | MACD(12,26,9) on aggregated data | Medium-term swing trades |
| 1d candles | MACD(6,13,5) | Crypto equity analysis |

**CoinGecko sparkline → MACD:**
```python
spark = c.get("sparkline_in_7d", {}).get("price", [])
def ema(arr, p):
    k = 2/(p+1); r = [arr[0]]
    for i in range(1, len(arr)): r.append(arr[i]*k + r[-1]*(1-k))
    return r
e12 = ema(spark, 12); e26 = ema(spark, 26)
macd_line = [e12[i]-e26[i] for i in range(len(e12))]
signal = ema(macd_line, 9)
histogram = [macd_line[i]-signal[i] for i in range(len(macd_line))]
```

## Multi-Timeframe MACD Checker

**`scripts/crypto-macd-mtf.py`** — checks MACD on 1h/4h/1d for any coin.

Key pattern: CoinGecko ID mapping:
```python
SYMBOL_TO_ID = {"BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana", ...}
def coin_id(symbol):
    return SYMBOL_TO_ID.get(symbol.upper(), symbol.lower())
```

**Entry only if ALL THREE timeframes align:**
- 1h MACD: bullish crossover within last 12 candles
- 4h MACD: MACD line above signal line
- Price above 1d VWAP

## Crypto Scanner v2 (MACD + Volume Spike)

**`scripts/fast-crypto-scanner.py` v2:**
- Scans CoinGecko top 250 coins
- Computes MACD(12,26,9) from 7-day sparkline prices
- Computes volume spike ratio (current_vol / 24h_avg)
- Each mover shows: symbol, price, 1h/24h change %, MACD line/signal/histogram, cross status (BULLISH/BEARISH), histogram direction (UP/DN)
- Outputs in readable format with emoji indicators

## Crypto Trading Bot Scanner (MACD + Buy Signals)

**`scripts/crypto-trading-bot-scanner.py`:**
- Scans CoinGecko top 50 by volume
- Filters: volume > $10M, 1h change > 3%, price > $0.01
- Shows READY TO TRADE (MACD Bullish + Histogram Rising) vs WAITING
- READY coins include simulated order placement instructions

## Alpaca Crypto WebSocket Stream

Market data for crypto uses separate endpoints from stocks:
- **WebSocket**: `wss://stream.data.alpaca.markets/v1beta3/crypto/us`
- **REST**: `https://data.alpaca.markets/v1beta3/crypto/us/latest/trades?symbols=BTC/USD`
- The `v2/iex` and `v2/sip` endpoints do NOT support crypto symbols
- Channels: trades, quotes, bars, dailyBars, updatedBars, orderbooks
- 24/7 availability — no market close

## Live Data Feed (Alpaca WebSocket)

**`scripts/live-data-feed.py`:**
- Subscribes to 30 symbols (Alpaca free tier cap)
- Channels: trades (`t`), quotes (`q`), 1-minute bars (`b`)
- Auto-detects: wide spreads (>5%), volume spikes (>3x avg)
- Reconnects automatically on disconnect
- Supports custom subscription: `--subscribe BTC/USD,ETH/USD,QQQ`

## Related Files

| File | Purpose |
|------|---------|
| `scripts/coingecko_cache.py` | File-based cache (60s TTL) |
| `scripts/fast-crypto-scanner.py` | Crypto scanner v2 with MACD |
| `scripts/crypto-trading-bot-scanner.py` | MACD + buy signal generation |
| `scripts/crypto-macd-mtf.py` | Multi-timeframe MACD checker |
| `scripts/crypto-stop-monitor.py` | 24/7 stop-loss monitor |
| `scripts/live-data-feed.py` | Alpaca WebSocket live stream |
| `scripts/pair-blacklist.json` | Meme coin / rugpull filter |