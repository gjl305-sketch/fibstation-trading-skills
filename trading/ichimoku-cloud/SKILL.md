---
name: ichimoku-cloud
description: >
  Ichimoku Kinko Hyo five-line system for trend evaluation. Tenkan/Kijun crossovers,
  cloud position, Chikou confirmation. Pure pandas. Use for trend confirmation
  on higher timeframes before momentum entry.
category: trading
---

# Ichimoku Kinko Hyo

Five-line Japanese trend system. Cloud confirms trend direction.

Based on: Vibe-Trading (HKUDS/Vibe-Trading).

## When This Applies

- Trend confirmation on higher timeframes (15min, 1H, daily)
- Filtering momentum entries against prevailing trend
- Identifying support/resistance via cloud boundaries

## Five Lines

| Line | Japanese | Calculation | Meaning |
|------|----------|-------------|---------|
| Tenkan-sen | Conversion | (9H+9L)/2 | Short-term trend |
| Kijun-sen | Base | (26H+26L)/2 | Medium-term trend |
| Senkou Span A | Leading A | (Tenkan+Kijun)/2, shifted +26 | Upper cloud |
| Senkou Span B | Leading B | (52H+52L)/2, shifted +26 | Lower cloud |
| Chikou Span | Lagging | Close, shifted -26 | Confirmation |

## Signal Logic

Only trigger on TK crossover events with filters:

| Signal | Condition |
|--------|-----------|
| **Strong Buy** | Bullish TK cross + price above cloud + cloud bullish (A > B) |
| **Strong Sell** | Bearish TK cross + price below cloud + cloud bearish (A < B) |
| **Stand aside** | All other cases |

Warm-up: 78 candles minimum (52+26).

## Implementation

```python
import pandas as pd
import numpy as np

def ichimoku(df, tenkan=9, kijun=26, senkou_b=52, displacement=26):
    """Compute Ichimoku lines. df must have High, Low, Close columns."""
    high, low, close = df['High'], df['Low'], df['Close']

    tenkan_sen = (high.rolling(tenkan).max() + low.rolling(tenkan).min()) / 2
    kijun_sen = (high.rolling(kijun).max() + low.rolling(kijun).min()) / 2
    senkou_a = ((tenkan_sen + kijun_sen) / 2).shift(displacement)
    senkou_b_line = ((high.rolling(senkou_b).max() + low.rolling(senkou_b).min()) / 2).shift(displacement)
    chikou = close.shift(-displacement)

    return tenkan_sen, kijun_sen, senkou_a, senkou_b_line, chikou

def ichimoku_signal(df, **kwargs):
    """Generate signal: 1=long, -1=short, 0=stand aside."""
    tenkan, kijun, senkou_a, senkou_b, chikou = ichimoku(df, **kwargs)
    signal = pd.Series(0, index=df.index)

    # Bullish TK cross
    bull_cross = (tenkan > kijun) & (tenkan.shift(1) <= kijun.shift(1))
    # Bearish TK cross
    bear_cross = (tenkan < kijun) & (tenkan.shift(1) >= kijun.shift(1))

    price = df['Close']
    cloud_top = pd.concat([senkou_a, senkou_b], axis=1).max(axis=1)
    cloud_bot = pd.concat([senkou_a, senkou_b], axis=1).min(axis=1)
    cloud_bullish = senkou_a > senkou_b

    # Strong buy: bull cross + above cloud + bullish cloud
    signal[bull_cross & (price > cloud_top) & cloud_bullish] = 1
    # Strong sell: bear cross + below cloud + bearish cloud
    signal[bear_cross & (price < cloud_bot) & ~cloud_bullish] = -1

    return signal
```

## Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| tenkan | 9 | Conversion line period |
| kijun | 26 | Base line period |
| senkou_b | 52 | Leading Span B period |
| displacement | 26 | Forward/backward shift |

## Integration With Your Stack

- **15min bars**: Ichimoku on higher TF confirms trend direction
- **germ-strategy entry**: Only enter momentum trades aligned with Ichimoku cloud direction
- **germ-strategy exit**: Ichimoku TK cross against position = exit signal

## Pitfalls

- Needs 78 candles minimum — first 78 bars have no signal
- Only trigger on TK crossover events, not continuous line comparison
- Cloud alone is not a signal — needs TK cross as trigger
