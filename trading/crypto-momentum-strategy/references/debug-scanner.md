# Crypto Scanner Debugging

Use these scripts when the scanner returns empty output or unexpected results.

## Quick Connectivity Check

```python
#!/usr/bin/env python3
"""Test CoinGecko API connectivity."""
import urllib.request, json

# Ping test
url = "https://api.coingecko.com/api/v3/ping"
req = urllib.request.Request(url, headers={"User-Agent": "HermesTrader/1.0"})
with urllib.request.urlopen(req, timeout=10) as resp:
    print("Ping:", json.loads(resp.read()))

# Markets test (small query)
url2 = "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=5&page=1&sparkline=false&price_change_percentage=1h,24h,7d"
req2 = urllib.request.Request(url2, headers={"Accept": "application/json", "User-Agent": "HermesTrader/1.0"})
with urllib.request.urlopen(req2, timeout=15) as resp2:
    data = json.loads(resp2.read())
    print(f"Got {len(data)} coins")
    for c in data[:3]:
        print(f"  {c['symbol'].upper()}: {c.get('price_change_percentage_24h', 'N/A')}")
```

## Alpaca Pairs Filter Check

Check which ALPACA_PAIRS appear in CoinGecko data and their scores:

```python
#!/usr/bin/env python3
"""Check Alpaca pairs coverage and scores."""
import json, urllib.request

ALPACA_PAIRS = [
    "BTC", "ETH", "SOL", "ADA", "DOGE", "XRP",
    "AVAX", "DOT", "LINK", "MATIC", "UNI", "AAVE",
    "PEPE", "SHIB", "ARB", "OP", "SUI", "APT",
    "NEAR", "FIL", "ATOM", "LTC", "BCH", "ETC",
]

url = ("https://api.coingecko.com/api/v3/coins/markets"
       "?vs_currency=usd&order=market_cap_desc&per_page=250"
       "&page=1&sparkline=false&price_change_percentage=1h,24h,7d")
req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "HermesTrader/1.0"})
with urllib.request.urlopen(req, timeout=15) as resp:
    data = json.loads(resp.read())

found = []
for coin in data:
    sym = coin["symbol"].upper()
    if sym in ALPACA_PAIRS:
        chg_24h = coin.get("price_change_percentage_24h") or 0
        chg_1h = coin.get("price_change_percentage_1h_in_currency") or 0
        vol = coin.get("total_volume", 0)
        price = coin.get("current_price", 0)
        mcap = coin.get("market_cap", 0)
        vol_ratio = vol/mcap if mcap else 0
        found.append((sym, chg_24h, chg_1h, price, vol, vol_ratio))

found.sort(key=lambda x: abs(x[1]), reverse=True)
print(f"Found {len(found)}/24 Alpaca pairs:")
for sym, chg24, chg1, price, vol, vr in found:
    flags = []
    if abs(chg24) >= 3: flags.append(f"PRICE_OK({chg24:+.1f}%)")
    if vr >= 0.05: flags.append(f"VOL_OK({vr:.3f})")
    if chg1 >= 2: flags.append(f"1H_OK({chg1:+.1f}%)")
    flag_str = " ".join(flags) if flags else "BELOW_THRESHOLD"
    print(f"  {sym:<8} 24h:{chg24:>+7.1f}%  1h:{chg1:>+6.1f}%  ${price:>10,.4f}  Vol:${vol/1e6:>8.1f}M  [{flag_str}]")
```

## Diagnosis Flow

When scanner returns empty:
1. **Run connectivity check** — confirms CoinGecko API is reachable
2. **Run Alpaca pairs check** — shows which pairs exist in data and their scores
3. **Interpret results**:
   - All pairs below threshold → market is flat/red, normal behavior
   - API returns no data → transient network issue, retry in 30s
   - Some pairs missing from data → CoinGecko doesn't list them (normal for small caps)
4. **Re-run scanner** — usually succeeds on retry after transient failures
