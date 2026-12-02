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
| Hard stop | 5% from entry | **DEPRECATED** — replaced by 10% fixed trailing stop (2026-07-25 revision) |
| Trailing | 3% | **DEPRECATED** — replaced by 10% fixed trailing stop (never ratcheted) |
| Daily loss limit | NONE | Removed 2026-07-20 per user |
| State file | `.stop_loss_state.json` | Persisted across sessions |

See `kill-switch-hierarchy` SKILL.md §Canonical Risk Parameters for the current strategy: **10% fixed trailing stop (never adjusted), 30% hard profit target, ratchets +8%/+15%/+23% for profit-taking only (do NOT move the stop)**.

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
