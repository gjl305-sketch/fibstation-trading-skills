# Python MACD Analysis Script (2026-06-08)

## Purpose
Computes MACD(12,26,9), ATR(14), relative volume, dollar volume, and spread % from Alpaca MCP `get_stock_bars` daily data. Applies all trading bot filters and outputs qualification status for each symbol.

## Usage
1. Call `mcp_alpaca_get_stock_bars(symbols=..., timeframe="1Day", days=60, feed="iex")`
2. Save the cached result (in `~/.hermes/cache/terminal/hermes-results/call_*.txt`)
3. Run script with the cache file path:
   ```bash
   python3 /c/Users/germi/AppData/Local/hermes/scripts/analyze_macd.py <cache_file>
   ```

## Script: analyze_macd.py
```python
#!/usr/bin/env python3
import json
import sys

def ema(values, period):
    k = 2 / (period + 1)
    ema_vals = [values[0]]
    for v in values[1:]:
        ema_vals.append(v * k + ema_vals[-1] * (1 - k))
    return ema_vals

def compute_macd(closes, fast=12, slow=26, signal=9):
    if len(closes) < slow:
        return None
    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)
    macd_line = [f - s for f, s in zip(ema_fast, ema_slow)]
    signal_line = ema(macd_line, signal)
    histogram = [m - s for m, s in zip(macd_line, signal_line)]
    return {
        'macd': macd_line[-1],
        'signal': signal_line[-1],
        'histogram': histogram[-1],
        'hist_rising': histogram[-1] > histogram[-2] if len(histogram) > 1 else False,
        'hist_falling_3': all(histogram[-i] < histogram[-i-1] for i in range(1, 4)) if len(histogram) >= 4 else False,
        'macd_above_signal': macd_line[-1] > signal_line[-1]
    }

def compute_atr(highs, lows, closes, period=14):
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
    atr = sum(trs[:period]) / period
    for tr in trs[period:]:
        atr = (atr * (period - 1) + tr) / period
    return atr

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 analyze_macd.py <cache_file>")
        sys.exit(1)
    
    with open(sys.argv[1]) as f:
        content = f.read()
    
    outer = json.loads(content)
    inner = json.loads(outer['result'])
    bars_data = inner['bars']
    
    results = {}
    for symbol, bars in bars_data.items():
        if len(bars) < 30:
            results[symbol] = {"error": f"insufficient bars ({len(bars)})"}
            continue
        
        closes = [bar['c'] for bar in bars]
        highs = [bar['h'] for bar in bars]
        lows = [bar['l'] for bar in bars]
        volumes = [bar['v'] for bar in bars]
        
        macd_result = compute_macd(closes)
        if not macd_result:
            results[symbol] = {"error": "MACD calc failed"}
            continue
        
        atr = compute_atr(highs, lows, closes)
        
        last_close = closes[-1]
        last_volume = volumes[-1]
        avg_vol_20 = sum(volumes[-20:]) / 20 if len(volumes) >= 20 else volumes[-1]
        rel_vol = last_volume / avg_vol_20 if avg_vol_20 > 0 else 0
        dollar_vol = last_close * last_volume
        spread_pct = (highs[-1] - lows[-1]) / last_close * 100 if last_close > 0 else 0
        
        qualifies = (
            macd_result['macd_above_signal'] and 
            macd_result['hist_rising'] and 
            not macd_result['hist_falling_3'] and 
            rel_vol >= 5 and 
            dollar_vol >= 500000 and 
            spread_pct <= 1.5
        )
        
        results[symbol] = {
            'close': last_close,
            'macd': round(macd_result['macd'], 4),
            'signal': round(macd_result['signal'], 4),
            'histogram': round(macd_result['histogram'], 4),
            'hist_rising': macd_result['hist_rising'],
            'macd_above_signal': macd_result['macd_above_signal'],
            'hist_falling_3': macd_result['hist_falling_3'],
            'atr': round(atr, 4) if atr else None,
            'atr_pct': round(atr / last_close * 100, 2) if atr and last_close else 0,
            'rel_vol': round(rel_vol, 2),
            'dollar_vol': round(dollar_vol / 1e6, 2),
            'spread_pct': round(spread_pct, 2),
            'qualifies': qualifies,
            'volume': last_volume,
            'avg_vol_20': round(avg_vol_20)
        }
    
    sorted_results = dict(sorted(results.items(), key=lambda x: (x[1].get('dollar_vol', 0) if isinstance(x[1], dict) else 0), reverse=True))
    print(json.dumps(sorted_results, indent=2))
```

## Output Format
```json
{
  "SYMBOL": {
    "close": 100.50,
    "macd": 2.34,
    "signal": 1.89,
    "histogram": 0.45,
    "hist_rising": true,
    "macd_above_signal": true,
    "hist_falling_3": false,
    "atr": 3.21,
    "atr_pct": 3.19,
    "rel_vol": 8.5,
    "dollar_vol": 15.2,
    "spread_pct": 1.2,
    "qualifies": true,
    "volume": 1500000,
    "avg_vol_20": 176000
  }
}
```

## Filter Criteria
| Metric | Threshold | Description |
|--------|-----------|-------------|
| MACD > Signal | Required | Bullish MACD crossover active |
| Hist Rising | Required | Momentum increasing |
| Hist Falling 3d | Must be False | No 3+ day momentum fade |
| Rel Volume | ≥ 5x | Unusual volume spike |
| Dollar Volume | ≥ $500K | Sufficient liquidity |
| Spread % | ≤ 1.5% | Tight spread (3% for pennies) |

## Notes
- Uses Alpaca IEX feed (free tier) — returns 0 bars for many small caps
- For small caps with <30 bars, script returns "insufficient bars" error
- Run in terminal from scripts directory: `python3 analyze_macd.py <cache_path>`
- Cache file format: nested JSON with outer `result` key containing inner `bars` object