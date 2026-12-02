# Sunday Overnight Premarket Scan Recipe

Use this when the Sunday 8 PM ET session opens and you need Monday's earliest movers.

## Key realities

- **`get_market_movers` is a candidate universe, not a filter.** After 4 PM ET Friday it may return a short list (e.g. 20 symbols) heavy with warrants and OTC names. Many of those symbols will have `null` overnight snapshots — ignore them.
- **Confirm the new session.** Live overnight data shows `dailyBar.t` of `YYYY-MM-15T00:00:00Z` (midnight UTC = 8 PM ET Sunday). Data with a Friday timestamp is stale.
- **Volume ratio on Sunday:** TradingView's `relative_volume_10d_calc` and premarket columns are often empty outside market hours, and `yfinance` 30-day averages are inflated by Friday's session. Use the Alpaca `dailyBar.v / prevDailyBar.v` ratio as the working "volume [Z]x" figure for voice alerts. Sanity-check the absolute share count.

## Option 1 — Direct Python (no MCP required)

Run inside a Hermes cron job or locally. Requires `requests` and `yfinance`.

```python
import os
import requests
import yfinance as yf

APCA = {
    "APCA-API-KEY-ID": os.environ["ALPACA_API_KEY"],
    "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"],
}

def get_movers():
    url = "https://data.alpaca.markets/v1beta1/screener/stocks/movers"
    r = requests.get(url, headers=APCA, timeout=15)
    r.raise_for_status()
    return r.json()

def get_overnight_snapshots(symbols):
    if not symbols:
        return {}
    syms = ",".join(symbols[:100])
    url = f"https://data.alpaca.markets/v2/stocks/snapshots?symbols={syms}&feed=overnight"
    r = requests.get(url, headers=APCA, timeout=20)
    r.raise_for_status()
    return r.json()

def get_float_millions(symbol):
    try:
        info = yf.Ticker(symbol).info
        shares = info.get("floatShares") or info.get("sharesOutstanding") or 0
        return shares / 1_000_000 if shares else 0.0
    except Exception:
        return 0.0

movers = get_movers()
candidates = []
for category in ["gainers", "losers", "most_active"]:
    for s in movers.get(category, []):
        sym = s.get("symbol")
        if sym and sym not in candidates:
            candidates.append(sym)

snaps = get_overnight_snapshots(candidates)

top = []
for sym, snap in snaps.items():
    if not snap:
        continue
    db = snap.get("dailyBar", {})
    pdb = snap.get("prevDailyBar", {})
    price = snap.get("latestTrade", {}).get("p") or db.get("c")
    prev_close = pdb.get("c")
    if not prev_close:
        continue
    gap = (price - prev_close) / prev_close * 100
    vol = db.get("v", 0)
    prev_vol = pdb.get("v", 0)
    vr = vol / prev_vol if prev_vol else 0
    fl_m = get_float_millions(sym)
    # Sunday/overnight alert signal
    if abs(gap) >= 10 and vr >= 5 and fl_m <= 20:
        top.append({
            "symbol": sym,
            "price": price,
            "gap_pct": gap,
            "volume": vol,
            "volume_ratio": vr,
            "float_m": fl_m,
        })

top.sort(key=lambda x: abs(x["gap_pct"]), reverse=True)
for t in top[:5]:
    print(f"{t['symbol']}: ${t['price']:.2f}, gap {t['gap_pct']:+.1f}%, "
          f"vol {t['volume']:,} ({t['volume_ratio']:.1f}x), float {t['float_m']:.2f}M")
```

## Option 2 — MCP tools

```bash
# 1. Confirm overnight feed status (clock may still say "closed")
mcp_alpaca_get_clock

# 2. Pull live snapshots
mcp_alpaca_get_stock_snapshot(
  feed="overnight",
  symbols="CAST,VSME,UBXG,CUPR,DSY,ASTN"
)

# 3. Check overnight tradability
mcp_alpaca_get_asset(symbol="CAST")

# 4. Verify catalyst
mcp_alpaca_get_news(
  symbols="CAST,VSME",
  start="2026-06-12",
  sort="desc",
  limit=20
)
```

## Get float from Yahoo Finance (browser)

Navigate to `https://finance.yahoo.com/quote/<SYMBOL>/key-statistics/` and run:

```js
Array.from(document.querySelectorAll('tr'))
  .filter(r => r.innerText && r.innerText.toLowerCase().includes('float'))
  .map(r => r.innerText)
```

Or use `yfinance` directly:

```python
info = yf.Ticker("SYMBOL").info
float_m = info.get("floatShares", 0) / 1_000_000
```

## Voice and delivery

Use the exact concise format:

```text
Sunday premarket alert! [Symbol] gapping [X]%, float [Y] million, volume [Z]x. Early mover detected.
```

Generate with `text_to_speech`; the tool returns a `MEDIA:<path>` tag. Embed that tag in the final cron response body for Telegram auto-delivery.

## What counts as a Sunday quality setup?

- Gap magnitude ≥ 10%
- Prior-day volume ratio ≥ 5x
- Float ≤ ~20M (preferably < 10M)
- Catalyst verified, or at least a clear continuation from Friday AH momentum

Be extra skeptical of tiny absolute volumes: a 44× ratio on 178 shares is noise, not a setup.
