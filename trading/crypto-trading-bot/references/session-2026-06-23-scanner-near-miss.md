# Session 2026-06-23 Scanner Near-Miss Report

## Scenario: Signals Found But Filtered by Existing Positions

The crypto trading bot scanner detected 2 valid signals that passed all three-stage filters (volume spike + momentum + MACD bullish), but no new orders were placed because both signals matched existing positions.

## Results (16:16 UTC)

### Candidates (Vol+Momentum+MACD Confirmed)
| Pair | Volume Spike | Momentum | RSI | MACD Status |
|------|-------------|----------|-----|-------------|
| AAVE/USD | 3.0x | 3.4% | 62.5 | Bullish |
| UNI/USD | 1.9x | 0.5% | 55.8 | Bullish |

### SKIPPED
- AAVE: Already in position (27.19 @ $2,029.14, PnL: -$55.02)
- UNI: Already in position (1,354.21 @ $3,950.12, PnL: -$17.21)

## Scanner Enhancement Applied

Modified `crypto-trading-bot-scanner.py` to display candidates table before skipped list, providing visibility into what signals were detected even when no orders are placed.

**Before patch:** Only showed order count and skipped list, no visibility into actual candidates.

**After patch:** Shows full candidate breakdown with volume ratio, momentum, and RSI values.

## Code Change
Added candidate display block in `scan_and_trade()`:
```python
if candidates:
    lines.append("")
    lines.append("📊 CANDIDATES:")
    for c in candidates[:3]:
        lines.append(f"  {c['pair']}: vol:{c['vol_ratio']:.1f}x mom:{c['momentum']:.1f}% rsi:{c['rsi']}")
```

## Key Insight

When scanner reports `N signals (vol+momentum confirmed)` but no orders placed, check if held_positions contains the signal symbols. This is expected behavior - the bot correctly avoids duplicating positions.