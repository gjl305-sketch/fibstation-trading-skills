# Auto Stop-Loss Enforcement

Every trade MUST go through `auto_stop_loss.py` before execution.

## Usage

```python
from auto_stop_loss import get_enforcer
enforcer = get_enforcer()
result = enforcer.wrap_order(symbol="XRP/USD", side="buy", qty=9, price=1.09)
if result["blocked"]:
    print(f"BLOCKED: {result['reason']}")
else:
    place_order(result["order"])
    place_order(result["stop_loss"])
```

## Parameters (from germ-strategy backtest)

| Parameter | Value | Notes |
|-----------|-------|-------|
| Hard stop | 5% from entry | Never moves down |
| Trailing | 3% | Activates after +5% profit |
| Daily loss limit | NONE | Removed 2026-07-20 per user |
| State file | `.stop_loss_state.json` | Persisted across sessions |

## ATR Ratchet Ladder

| Trigger | Lock |
|---------|------|
| +5% | +2% |
| +10% | +5% |
| +15% | +10% |
| +20% | +15% |
| +30% | +25% |

## Exit Confirmation (need 2+ signals)

1. MACD bearish flip — fast crosses below signal
2. RSI overbought — >70 and turning down
3. Volume shrinking — 3+ bars declining volume
4. Distribution — red candle on >1.2x avg volume
5. Momentum stall — close below recent high, red candle

Only active after 5+ bars held AND 1%+ profit reached.

## File Location

`C:\Users\germi\OneDrive\Desktop\fib-station-main\scripts\auto_stop_loss.py`
