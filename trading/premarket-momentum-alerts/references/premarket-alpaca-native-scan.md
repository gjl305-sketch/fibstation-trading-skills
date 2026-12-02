# Alpaca-Native Premarket Gap Scan (No TradingView)

## When to Use
- Before 8 AM ET when TradingView screener returns `totalCount: 0`
- When `premarket-alert.py` returns `{"status": "ready"}` (skeleton stub — no real scan)
- When TradingView API is unreachable or returning stale data
- As a complement to TradingView for cross-referencing premarket moves

## Core Technique: Quote-vs-Close Gap Detection

Alpaca's `get_stock_latest_quote` and `get_stock_snapshot` return **live premarket quotes** even when the market is closed. The `latestQuote.ap` (ask) and `latestQuote.bp` (bid) reflect current premarket pricing, while `dailyBar.c` is the prior session close.

**Gap % formula:**
```
gap_pct = (quote_ask - dailyBar_close) / dailyBar_close * 100
```

## Step-by-Step Scan Sequence

### 1. Check Market Status
```python
# MCP: get_clock()
# Returns: {"is_open": false, "next_open": "2026-06-30T09:30:00-04:00", ...}
# If is_open=false AND timestamp < next_open → premarket window
```

### 2. Get Quotes for Watchlist
```python
# MCP: get_stock_latest_quote(symbols="AAPL,MSFT,NVDA,TSLA,...")
# Returns: {quotes: {SYM: {ap: ask_price, bp: bid_price, bs: bid_size, ...}}}
# 
# Key fields:
#   ap = ask price (premarket if market closed)
#   bp = bid price (premarket if market closed)
#   as = ask size (liquidity indicator)
#   t  = timestamp of last quote update
```

### 3. Get Snapshots for Reference Prices
```python
# MCP: get_stock_snapshot(symbols="SYM1,SYM2,...")
# Returns: {SYM: {dailyBar: {c: close, v: volume, ...}, prevDailyBar: {...}, ...}}
#
# Key fields:
#   dailyBar.c = prior session close (reference for gap calculation)
#   dailyBar.v = prior session volume
#   prevDailyBar.c = day-before close
#   prevDailyBar.v = day-before volume
```

### 4. Calculate Gaps and Filter
```python
setups = []
for symbol in quotes:
    q = quotes[symbol]
    s = snapshots[symbol]
    
    ask = q["ap"]
    bid = q["bp"]
    prev_close = s["dailyBar"]["c"]
    
    if ask <= 0 or prev_close <= 0:
        continue  # Skip illiquid/no-data symbols
    
    gap_pct = (ask - prev_close) / prev_close * 100
    
    # Use mid price for more reliable signal when spread is wide
    if ask > 0 and bid > 0:
        mid = (ask + bid) / 2
        spread_pct = (ask - bid) / mid * 100
    else:
        mid = ask or bid
        spread_pct = 0
    
    # Filter: minimum 3% gap, reasonable spread
    if abs(gap_pct) >= 3.0 and spread_pct < 15:
        setups.append({
            "symbol": symbol,
            "ask": ask,
            "bid": bid,
            "mid": mid,
            "prev_close": prev_close,
            "gap_pct": gap_pct,
            "spread_pct": spread_pct,
            "volume": s["dailyBar"]["v"]
        })
```

### 5. Score and Rank
Use the standard scoring table from the parent skill, with these premarket-specific adjustments:
- **Gap magnitude**: >10% = 25pts, >5% = 20pts, >3% = 15pts
- **Spread tightness**: <5% = 10pts, <10% = 7pts, >15% = 0pts (liquidity risk)
- **Prior day volume**: >1M = strong signal, <100K = thin (caution)

### 6. Calculate Entry/Stop/Target
```python
def calc_levels(price, gap_pct):
    if gap_pct > 0:  # Bullish
        entry = price
        stop = price * 0.97   # 3% stop
        target = price * 1.05  # 5% target
    else:  # Bearish
        entry = price
        stop = price * 1.03
        target = price * 0.95
    return entry, stop, target
```

## Real Example — June 30, 2026 (7:40 AM ET)

| Symbol | Ask | Close | Gap % | Spread % | Signal |
|--------|-----|-------|-------|----------|--------|
| NVDA | $211.65 | $194.92 | +8.6% | 8.0% | ✅ Strong |
| MARA | $16.08 | $14.02 | +14.7% | 24.5% | ⚠️ Wide spread |
| SNAP | $5.01 | $4.415 | +13.5% | 24.5% | ⚠️ Wide spread |
| TSLA | $433.20 | $411.69 | +5.2% | 10.5% | ✅ Good |
| AAPL | $295.57 | $281.69 | +4.9% | 9.7% | ✅ Good |
| SOFI | $19.15 | $18.18 | +5.3% | 9.7% | ✅ Good |
| RIOT | (bid $24.12) | $27.75 | -13.1% | N/A | 📉 Short signal |

**Key insight:** Wide bid/ask spreads (>15%) indicate thin premarket liquidity — use LIMIT orders, not market orders. NVDA and TSLA had the tightest spreads and highest reliability.

## Pitfalls

### 1. Skeleton Script Trap
`C:\Users\germi\premarket-alert.py` is a **stub** that only outputs config JSON:
```json
{"status": "ready", "scanner": "premarket-alert", "symbols": [...]}
```
It does NOT scan anything. When you see `status: ready`, fall back to this Alpaca-native approach.

### 2. Zero Ask Price
Some symbols return `ap: 0` in premarket (no ask size available). This means:
- No sellers at any price → illiquid
- OR no market makers quoting yet
- Use `bp` (bid) alone for gap calc, but treat as lower-confidence signal

### 3. Wide Spreads ≠ Real Moves
A 13% gap with a 24% spread (like SNAP) is NOT a reliable 13% move — it means the market is illiquid and the "gap" is mostly spread noise. Prefer setups where spread < 10% of price.

### 4. MSYS Path Issues for Payload Files
When writing JSON payloads for curl delivery from cron:
- ❌ `/tmp/payload.json` — doesn't persist between MSYS and Windows
- ✅ `C:/Users/germi/AppData/Local/hermes/scripts/payload.json` — works everywhere
- ✅ Write via `write_file` tool, then reference with full Windows path in curl

### 5. `--data-binary @file` in MSYS
```bash
# ❌ FAILS — exit code 26 (MSYS path translation issue)
curl ... --data-binary @/tmp/alert.json

# ✅ WORKS — pipe via cat
cat "/c/Users/germi/path/to/payload.json" | curl ... --data-binary @-

# ✅ WORKS — use Windows-native path
curl ... --data-binary @"C:/Users/germi/path/to/payload.json"
```

## Integration with TradingView Scanner
This Alpaca-native approach is a **complement**, not a replacement:
- **Alpaca-native**: Works 4 AM ET onward, uses real quote data, no API key needed
- **TradingView**: Works 8 AM ET onward, includes float data, better for full scoring
- **Best practice**: Run Alpaca-native at 4-8 AM for early signals, then cross-reference with TradingView at 8+ AM

## Voice Template for Alpaca-Native Scans
```
Alert! Found [N] premarket movers. 
[SYM1] at [price], up [X] percent from close. Entry [price], stop [stop], target [target].
[SYM2] at [price], up [X] percent. Entry [price], stop [stop], target [target].
Be fast, be decisive. Market opens in [time].
```
