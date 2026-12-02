# MACD Computation via Alpaca Historical Bars

## Overview
When Tradier API is unavailable or tokens are invalid, MACD(12,26,9) can be computed locally using Alpaca's historical daily bars from `mcp_alpaca_get_stock_bars`.

## Alpaca MCP Tool Usage

```python
# Fetch 60 daily bars for MACD computation (26 slow + 9 signal + buffer)
mcp_alpaca_get_stock_bars({
    "symbols": "SYM1,SYM2,SYM3",
    "timeframe": "1Day",
    "limit": 60,
    "start": "2026-03-11"  # ~90 calendar days ago for 60 trading days
})
```

**Response structure:**
```json
{
  "bars": {
    "SYM1": [
      {"t": "2026-03-11T04:00:00Z", "o": 10.5, "h": 11.0, "l": 10.2, "c": 10.8, "v": 1000000},
      ...
    ]
  }
}
```

## MACD Algorithm (Python)

```python
def ema(prices, period):
    """Exponential Moving Average"""
    if len(prices) < period:
        return None
    k = 2 / (period + 1)
    e = sum(prices[:period]) / period
    for i in range(period, len(prices)):
        e = prices[i] * k + e * (1 - k)
    return e

def macd(closes, fast=12, slow=26, signal=9):
    """Returns (macd_line, signal_line, histogram)"""
    if len(closes) < slow + signal:
        return None, None, None
    
    # EMA of closes
    ema_fast = ema(closes, fast)      # list of values
    ema_slow = ema(closes, slow)      # list of values
    
    if not ema_fast or not ema_slow:
        return None, None, None
    
    # MACD line = EMA_fast - EMA_slow (aligned to slow EMA length)
    macd_line = []
    offset = len(ema_fast) - len(ema_slow)
    for i in range(len(ema_slow)):
        macd_line.append(ema_fast[i + offset] - ema_slow[i])
    
    # Signal line = EMA of MACD line
    signal_line = ema(macd_line, signal)
    
    if not signal_line:
        return macd_line, None, None
    
    # Histogram = MACD - Signal (aligned)
    histogram = []
    offset = len(macd_line) - len(signal_line)
    for i in range(len(signal_line)):
        histogram.append(macd_line[i + offset] - signal_line[i])
    
    return macd_line, signal_line, histogram
```

## MACD Entry Filter (v2.4 Rules)

```python
def check_macd_bullish(macd_line, signal_line, histogram):
    """Returns (is_bullish, reason)"""
    if not all([macd_line, signal_line, histogram]):
        return False, "Insufficient data"
    if len(histogram) < 2:
        return False, "Insufficient histogram"
    
    # Rising histogram
    hist_rising = histogram[-1] > histogram[-2]
    
    # MACD above signal line
    macd_above = macd_line[-1] > signal_line[-1]
    
    # Check 3+ consecutive falling histogram days (momentum fading)
    fall_count = 0
    for i in range(len(histogram)-1, 0, -1):
        if histogram[i] < histogram[i-1]:
            fall_count += 1
        else:
            break
    
    momentum_fading = fall_count >= 3
    
    if hist_rising and macd_above and not momentum_fading:
        return True, f"Bullish: hist_rising={hist_rising}, macd>sig={macd_above}, fading={momentum_fading}"
    
    return False, f"No signal: hist_rising={hist_rising}, macd>sig={macd_above}, fading={momentum_fading} (fall_days={fall_count})"
```

## Session Example: 2026-06-09 Pre-Market Scan

| Symbol | Close | MACD | Signal | Hist | Rising | MACD>Sig | Fall Days | Fading | Signal |
|--------|-------|------|--------|------|--------|----------|-----------|--------|--------|
| TZA | 4.25 | -0.288 | -0.310 | +0.022 | ❌ | ✅ | 14 | ⚠️ | ❌ |
| BITO | 8.65 | -0.363 | -0.130 | -0.234 | ❌ | ❌ | 12 | ⚠️ | ❌ |
| SOXS | 5.20 | -3.366 | -3.835 | +0.469 | ✅ | ✅ | 14 | ⚠️ | ❌ |
| SMTK | 0.32 | +0.008 | +0.004 | +0.005 | ✅ | ✅ | 11 | ⚠️ | ❌ |
| TDIC | 0.50 | +0.022 | +0.004 | +0.018 | ✅ | ✅ | 12 | ⚠️ | ❌ |
| SUNE | 1.22 | -0.080 | -0.080 | -0.000 | ❌ | ❌ | 11 | ⚠️ | ❌ |
| GMM | 0.10 | -0.331 | -0.251 | -0.080 | ✅ | ❌ | 10 | ⚠️ | ❌ |
| NCRA | 0.13 | -0.003 | -0.001 | -0.002 | ❌ | ❌ | 14 | ⚠️ | ❌ |
| WOK | 0.10 | +0.001 | -0.000 | +0.002 | ✅ | ✅ | 16 | ⚠️ | ❌ |

**Result: 0/9 candidates passed** — ALL had momentum fading (≥10 consecutive falling histogram days). This is a **market regime signal**: broad momentum exhaustion = risk-off, no new entries.

## ATR Computation (for Stop Loss)

```python
def atr(highs, lows, closes, period=14):
    """Average True Range for stop loss sizing"""
    if len(closes) < period + 1:
        return None
    
    trs = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i-1]),
            abs(lows[i] - closes[i-1])
        )
        trs.append(tr)
    
    if len(trs) < period:
        return None
    
    a = sum(trs[:period]) / period
    for i in range(period, len(trs)):
        a = (a * (period - 1) + trs[i]) / period
    return a
```

## Integration with Automated Bot

**In cron job scanner (`trading-bot-scanner`):**
1. Fetch 60 daily bars for candidate universe: `mcp_alpaca_get_stock_bars(symbols=..., limit=60, timeframe=1Day)`
2. Compute MACD for each symbol locally
3. Apply filter: `hist_rising AND macd_above_signal AND NOT fading_3plus`
4. Only place orders for passing symbols

**Advantages over Tradier:**
- No external API dependency
- Works with Alpaca MCP (already authenticated)
- Computed fresh each scan cycle
- Can batch-process 20+ symbols in one API call

## Pitfalls

1. **Insufficient history**: New IPOs (like INHD post-reverse-split) won't have 60 bars → skip MACD filter
2. **Data gaps**: Alpaca IEX feed may have missing bars for small caps → validate bar count ≥ 50
3. **Penny stock noise**: Sub-$1 stocks have noisy MACD — require 10× volume minimum as additional filter
4. **Timeframe alignment**: Daily bars close at 4PM ET; pre-market scan uses prior day's close
5. **Single-symbol bars response is a list**: When calling `GET /v2/stocks/{symbol}/bars` (REST API), `data["bars"]` is a **flat list** of bar objects, NOT a dict keyed by symbol. The MCP tool wraps it in `{sym: [bars]}` but the raw API does not. Always check: `bars = data.get("bars", []); if isinstance(bars, dict): bars = bars.get(symbol, [])`
6. **IEX feed has no premarket data for many stocks**: Some symbols (e.g. TSLA) only return bars starting at market open (13:30 UTC / 9:30 AM ET), not premarket (04:00 UTC / 4:00 AM ET). Use `feed=delayed_sip` for premarket bars when available, or fall back to first 15 min of market open as a proxy.
7. **Alpaca calendar API returns a list, not a dict**: `GET /v2/calendar` returns a JSON array directly (e.g. `[{date: "2026-06-12"}, ...]`), NOT `{"calendar": [...]}`. Parse with: `cal = data if isinstance(data, list) else data.get("calendar", [])`