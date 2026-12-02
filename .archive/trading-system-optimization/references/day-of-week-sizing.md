# Aggressive Momentum Scalping - Day-of-Week Sizing Rules

## 2026-06-19 Optimization Results

Based on 342 historical trades, the following sizing adjustments are recommended:

| Day | Win Rate | Trades | Action |
|-----|----------|--------|--------|
| Monday | 31% | 39 | Base sizing |
| Tuesday | — | — | Base sizing |
| Wednesday | 0% | 5 | **SKIP or 0.5x sizing** |
| Thursday | 47% | 15 | **1.5x sizing (best day)** |
| Friday | — | — | Base sizing |

## Implementation

Add to `stock-gapper-trader.py` before position sizing:

```python
def get_day_mult() -> float:
    """Return sizing multiplier based on day-of-week performance."""
    dow = datetime.now().weekday()  # 0=Mon, 2=Wed, 3=Thu
    if dow == 2: return 0.5   # Wednesday - weak day
    if dow == 3: return 1.5   # Thursday - strong day
    return 1.0                 # Base sizing
```

Then multiply initial position size by this factor.

## Parameter Suggestions (Low WR Regime < 30%)

From optimization analysis, when WR < 30%, apply these adjustments:

```python
# Current (low WR regime detected)
MIN_GAP_PCT = 1.5        # tighten to 7.0
MIN_REL_VOL = 1.0        # increase to 4.0  
MIN_DOLLAR_VOL = 25000   # raise to 1_000_000
MAX_SPREAD_PCT = 5.0     # tighten to 0.5
```

These would reduce entries but improve quality. Apply after confirming 3-day track record at current settings.