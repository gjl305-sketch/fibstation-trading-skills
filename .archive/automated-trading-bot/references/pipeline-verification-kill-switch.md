# Pipeline Verification & Kill Switch Patterns

From ml4t/live and Vibe-Trading (HKUDS).

## Pipeline Verification

Verify technical parity between backtest and live at each stage:

| Stage | Check |
|-------|-------|
| Data | Same bars, timestamps, adjusted prices |
| Features | Same indicators (RSI, MACD, ATR) computed identically |
| Predictions | Same model outputs on same inputs |
| Signals | Same entry/exit decisions |
| Orders | Same order types, sizes, timing |
| Fills | Compare expected vs actual fill prices |

Run weekly or after any code change.

## Kill Switch Hierarchy

4-level emergency escalation:

| Level | Action | Trigger |
|-------|--------|---------|
| 1 | Pause signals | Drawdown > 3% intraday |
| 2 | Cancel orders | Drawdown > 5% or 3 consecutive losses |
| 3 | Flatten positions | Drawdown > 10% or system error |
| 4 | Full shutdown | Hardware/network failure or user command |

**Filesystem sentinel**: Write `HALT` file to project root.
Check on every scan cycle. If HALT exists, skip all trading.

**Per-broker halts**: Can halt one broker without stopping others.

**Fail-closed**: Unknown broker = denied. Malformed sentinel = denied.

## Event-Driven Confirmation

Combine news sentiment with technical signals:
- Technical: 60% weight (price action primary)
- Event: 40% weight (news sentiment overlay)
- Time decay: events lose impact exponentially (λ=0.1)
- Score range: -1.0 (bearish) to +1.0 (bullish)

## Ichimoku Cloud Confirmation

Use on higher timeframes (15min, 1H) to confirm trend direction:
- Only enter momentum trades aligned with cloud direction
- TK cross against position = exit signal
- Needs 78 candles minimum warm-up
