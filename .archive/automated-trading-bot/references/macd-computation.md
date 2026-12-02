# MACD Computation Reference

Exact formulas and Python implementation for MACD(12,26,9) used by the trading bot.

## Formulas

### EMA (Exponential Moving Average)
```
multiplier = 2 / (period + 1)
EMA[0] = price[0]
EMA[i] = (price[i] - EMA[i-1]) * multiplier + EMA[i-1]
```

### MACD Components
- **MACD Line** = EMA(12) - EMA(26)
- **Signal Line** = EMA(9) of MACD Line
- **Histogram** = MACD Line - Signal Line

### Entry Criteria (All Must Be True)
1. `MACD Line > Signal Line` (bullish crossover active)
2. `Histogram[-1] > Histogram[-2]` (histogram rising)
3. NOT `Histogram[-1] < Histogram[-2] < Histogram[-3] < Histogram[-4]` (no 3+ consecutive drops)

## Python Implementation

```python
def compute_macd(prices: list[float], fast=12, slow=26, signal=9) -> dict | None:
    """
    Compute MACD from closing prices.
    Returns dict with latest values and entry signals.
    """
    if len(prices) < slow:
        return None
    
    def ema(prices: list[float], period: int) -> list[float]:
        multiplier = 2 / (period + 1)
        ema_vals = [prices[0]]
        for price in prices[1:]:
            ema_vals.append((price - ema_vals[-1]) * multiplier + ema_vals[-1])
        return ema_vals
    
    ema_fast = ema(prices, fast)
    ema_slow = ema(prices, slow)
    
    macd_line = [f - s for f, s in zip(ema_fast, ema_slow)]
    signal_line = ema(macd_line, signal)
    histogram = [m - s for m, s in zip(macd_line, signal_line)]
    
    # Entry signals
    macd_above_signal = macd_line[-1] > signal_line[-1]
    histogram_rising = histogram[-1] > histogram[-2] if len(histogram) > 1 else False
    histogram_falling_3d = (
        all(histogram[i] < histogram[i-1] for i in range(-3, 0))
        if len(histogram) >= 4 else False
    )
    
    return {
        'macd': macd_line[-1],
        'signal': signal_line[-1],
        'histogram': histogram[-1],
        'histogram_prev': histogram[-2] if len(histogram) > 1 else None,
        'macd_above_signal': macd_above_signal,
        'histogram_rising': histogram_rising,
        'histogram_falling_3d': histogram_falling_3d,
        'entry_signal': macd_above_signal and histogram_rising and not histogram_falling_3d
    }
```

## Tradier Data Fetch

```python
import requests
from datetime import datetime, timedelta

def fetch_daily_bars(symbol: str, days=60) -> list[float]:
    """Fetch daily closes from Tradier for MACD computation."""
    url = "https://api.tradier.com/v1/markets/history"
    start = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    params = {"symbol": symbol, "interval": "daily", "start": start}
    headers = {"Authorization": f"Bearer {TRADIER_TOKEN}", "Accept": "application/json"}
    
    r = requests.get(url, headers=headers, params=params)
    data = r.json()
    
    if "history" in data and "day" in data["history"]:
        return [d["close"] for d in data["history"]["day"]]
    return []
```

## Validation Test Cases

| Symbol | Date | Prices (last 30) | Expected MACD | Expected Signal |
|--------|------|-----------------|---------------|-----------------|
| AAPL   | 2026-06-06 | [190, 192, 191, 193, 195, 194, 196, 198, 197, 199, 200, 202, 201, 203, 204, 205, 207, 206, 208, 210, 209, 211, 212, 214, 213, 215, 217, 216, 218, 220] | MACD > Signal, Hist rising | ENTRY ✅ |
| TSLA   | 2026-06-06 | [250, 248, 245, 243, 240, 238, 235, 233, 230, 228, 225, 223, 220, 218, 215, 213, 210, 208, 205, 203, 200, 198, 195, 193, 190, 188, 185, 183, 180, 178, 175] | MACD < Signal, Hist falling | NO ENTRY ❌ |

Run test: `python3 -c "from references.macd_computation import compute_macd, fetch_daily_bars; ..."`