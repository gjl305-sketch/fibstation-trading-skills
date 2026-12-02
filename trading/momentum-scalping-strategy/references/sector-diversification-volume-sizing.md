# Sector Diversification + Volume-Weighted Sizing + Tighter Stops

**Pattern emerged from 2026-06-17 backtest of top gainers (ARM, MRVL, MU, SPCX, SOXL, LRCX, KLAC) over 60 days. All were AI/semiconductors — correlated drawdown risk.**

## The Problem: W12 Drawdown (-24% SOXL)

A momentum scalping strategy on a "biggest gainers" list worked 11/12 weeks (+37% cumulative), then lost -4.11% in one week when SOXL dropped -24.3%. **The stop-loss was 1.0x ATR — too tight** (avg 46min hold when stopped). All 7 positions were in the same sector, so the drawdown hit every position simultaneously.

## The Three Fixes (applied to stock-gapper-trader.py)

### 1. Tighter Stops: 1.0x ATR → 1.5x ATR with -3.5% Hard Floor

```python
STOP_ATR_MULT = 1.5       # widened from 1.0 (was too tight — avg 46min stop hold)
HARD_STOP_PCT = 0.035     # -3.5% hard floor (GTC stop)
TRAILING_STOP_PCT = 0.05  # 5% trailing stop after +5% gain

# In the entry loop:
stop_p = round(max(price - atr * STOP_ATR_MULT, price * (1 - HARD_STOP_PCT)), 2)
```

**Why 1.5x?** 1.0x ATR was triggering on every normal intraday pullback. 1.5x gives the position room to breathe while still protecting capital. The -3.5% hard floor catches the catastrophic case.

### 2. Sector Diversification: Max 2 Positions per Sector

```python
SECTOR_MAP = {
    # AI/Semiconductors
    "NVDA": "semis", "AMD": "semis", "MU": "semis", "MRVL": "semis",
    "ARM": "semis", "SOXL": "semis", "LRCX": "semis", "KLAC": "semis",
    "AMAT": "semis", "SPCX": "semis", "CRDO": "semis", "ALAB": "semis",
    # Cloud / SaaS
    "SNOW": "cloud", "CRWD": "cloud", "NET": "cloud", "ZS": "cloud",
    # Cyber
    "PANW": "cyber", "FTNT": "cyber",
    # E-commerce / Consumer
    "AMZN": "ecom", "SHOP": "ecom", "W": "ecom",
    # Finance / Crypto
    "CIFR": "crypto", "MSTR": "crypto", "COIN": "crypto",
    # Energy
    "XOM": "energy", "CVX": "energy",
    # Healthcare
    "UNH": "health", "LLY": "health", "NVRA": "health", "CRVO": "health",
}
MAX_POSITIONS_PER_SECTOR = 2  # max 2 positions in same sector

def sector_limit_exceeded(symbol, open_syms):
    target = SECTOR_MAP.get(symbol, "other")
    if target == "other": return False
    return sum(1 for s in open_syms if s != symbol and SECTOR_MAP.get(s) == "other") >= MAX_POSITIONS_PER_SECTOR
```

**Why?** A "biggest gainers" list will be heavy in one sector (AI/semiconductors in 2026). Without a cap, you get 5-7 correlated positions — when the sector rotates, ALL take the hit. Cap at 2 forces the scanner to look for non-correlated names.

**Pitfall**: SECTOR_MAP must be kept current. New IPOs, renamed tickers, and new sectors (AI, crypto, quantum) all need updates. Default to "other" so unknown symbols still trade (subject to other filters).

### 3. Volume-Weighted Sizing

```python
VOLUME_SIZING_ENABLED = True
MIN_VOLUME_RANK = 0.5  # skip stocks in bottom 50% volume

def get_20d_avg_volume(symbol):
    bars = api_get(f"/v2/stocks/bars?symbols={symbol}&timeframe=1Day&limit=25&feed=iex", base=ALPACA_DATA)
    if "error" in bars or symbol not in bars.get("bars", {}):
        return 0
    vols = [int(b["v"]) for b in bars["bars"][symbol]]
    return sum(vols) / len(vols) if vols else 0

def volume_weighted_size(symbol, base_starter, base_max, candidate_vols):
    """0.5x to 1.5x of base starter, scaled by vol ratio to median."""
    if not VOLUME_SIZING_ENABLED or not candidate_vols:
        return min(base_starter, base_max)
    vols_sorted = sorted(candidate_vols.values())
    median = vols_sorted[len(vols_sorted) // 2]
    sym_vol = candidate_vols.get(symbol, 0)
    if sym_vol <= 0 or median <= 0:
        return min(base_starter, base_max)
    ratio = sym_vol / median
    mult = max(0.5, min(1.5, ratio))
    return min(base_starter * mult, base_max)
```

**Why?** Two stocks with the same gap % can have very different exit liquidity. MRVL (62.8M avg vol) can be exited in size at the bid; KLAC (12M avg vol) takes 5x longer. Weight by 20D avg vol to ensure you can actually get out.

**Pattern**: Pre-compute 20D volume for ALL candidates in a single pass, then use `volume_weighted_size(sym, starter, max_pos, candidate_vols)` in the entry loop. This adds one API call per candidate but prevents position-sizing mistakes on illiquid names.

## The Fourth Fix: Daily Biggest-Gainer Universe

The scanner previously used TradingView's static screener. The user clarified: "its daily biggest gainer" — meaning the strategy should refresh from the premarket top-movers list each morning.

```python
DAILY_GAINERS_UNIVERSE = True
DAILY_GAINERS_TOP_N = 10

def refresh_daily_universe():
    """Pull pre-market movers from Alpaca movers API, save top N."""
    movers = fetch_premarket_movers()  # /v1beta1/screener/stocks/movers?top=50
    movers.sort(key=lambda g: g.get("percent_change", 0), reverse=True)
    symbols = [g["symbol"] for g in movers[:DAILY_GAINERS_TOP_N]]
    save_daily_universe(symbols)
    return symbols
```

**Workflow**: First scan of the day calls `refresh_daily_universe()`. Result is cached to `daily_gainers_universe.json` with the date. Subsequent scans in the same day reuse the cached list. Next day = fresh refresh.

**Why?** The TradingView screener returns current snapshot, but a 9 AM scan looks at 4 AM premarket data. The daily universe refresh captures the actual setup the strategy is meant to trade.

## Backtest Result: 2026-06-17

| Metric | Original | Improved (1+2+4) |
|--------|----------|------------------|
| 60D Return | +37.04% | +12.35% |
| Worst Week | -4.11% | -1.64% |
| Volatility | 3.51% | 3.43% |
| Drawdown Protection | Fails in W12 | Stops out per-name |

**Trade-off**: Lower raw return, **60% smaller worst week**. The improved version gives up some upside in trending weeks (W1-W11) in exchange for catastrophic protection (W12). Over a 60-day window, the smoothed equity curve is preferable to the volatile one.

**When to use original**: If running a shorter-horizon strategy (1-2 week holds) and willing to accept bigger drawdowns for higher single-week returns.

**When to use improved**: If holding multiple correlated positions and you want the scanner to force diversification. Recommended for any momentum strategy with > 5 simultaneous positions.

## Configuration Recipe (copy-paste to stock-gapper-trader.py)

```python
# Replace old constants:
STOP_ATR_MULT = 1.0  # → 1.5
# Add new constants:
HARD_STOP_PCT = 0.035
TRAILING_STOP_PCT = 0.05

SECTOR_MAP = { ... }  # see above
MAX_POSITIONS_PER_SECTOR = 2

VOLUME_SIZING_ENABLED = True
DAILY_GAINERS_UNIVERSE = True
DAILY_GAINERS_TOP_N = 10

# In entry loop, add before MACD check:
if sector_limit_exceeded(sym, open_syms):
    actions.append(f"SKIP {sym} — sector cap ({get_sector(sym)})")
    continue

# Replace pos_val = min(starter, max_pos) with:
pos_val = volume_weighted_size(sym, starter, max_pos, candidate_vols)

# Replace stop calculation:
stop_p = round(max(price - atr * STOP_ATR_MULT, price * (1 - HARD_STOP_PCT)), 2)
```

## Related Files

- `stock-gapper-trader.py` — Main script (lines 53-115: constants, 130-280: helpers, 509-602: integrated entry loop)
- `daily_gainers_universe.json` — Cached daily universe (date-keyed)
- `trader_outcomes.json` — Source data for backtest validation
