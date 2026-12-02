# Session 2026-06-22: Stop-Loss Violation Without Protection

## Situation
DOT/USD position of 422.61 shares at $1.0153 entry dropped to $0.9467 (-6.76%) but had **no active stop orders** to protect the downside. Limit sell orders existed only above the current price, providing zero downside protection.

## Key Findings

### Scanner Output (No Hot Signals)
- No hot signals (Score ≥50) detected in scan
- Market condition: Flat momentum across major crypto pairs (all < 3% 1h moves)

### Position Status (Verified via Alpaca API)
| Symbol | Qty | Entry | Current | P&L | Stop Protection |
|--------|-----|-------|---------|-----|-----------------|
| AAVEUSD | 27.19 | $74.61 | $75.46 | **+1.13%** | Limit sells above |
| DOTUSD | 422.61 | $1.0153 | $0.9467 | **-6.76%** | **None** |
| XRPUSD | 0.35 | $1.14 | $1.1314 | -0.75% | Limit sells above |

### Open Orders Analysis (Critical Finding)
```
DOT/USD: limit sell 126.78 @ $1.1168 (above current $0.9467)
DOT/USD: limit sell 211.31 @ $1.0661 (above current $0.9467)
```
**Both limit sells are ABOVE market price — no downside protection.**

## Pattern Identified

**Scale-out limit orders above current price ≠ downside protection.**

DOTUSD had:
- 126.78 shares in limit sell orders at $1.1168 (never executed, above market)
- 211.31 shares in limit sell orders at $1.0661 (never executed, above market)
- **Zero stop/oco orders** on the position

When the position breached -5% (warning threshold), it continued declining to -6.76% because there was no mechanical stop to cap the loss.

## Corrective Action Required

When a position shows -5%+ unrealized loss:
1. **Immediately verify stop orders exist** - check `/orders?status=open&symbols=SYMBOL` for stop/oco orders
2. **If no stops, place protective stop immediately** - use limit sell at -8% threshold (crypto hard stop)
3. **Do NOT rely on scale-out limits alone** - they only take profits, they don't stop losses
4. **Voice alert required** - positions approaching -8% hard stop without protection trigger urgent voice alerts

## Diagnostic Commands Used

```bash
# Check position P&L
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/positions/DOTUSD"

# Check for stop protection
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=DOT%2FUSD"
```

## Voice Alert Generated

```text
Crypto stop alert! DOTUSD at negative five point five four percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected.
```

## Reference
This session confirms the pattern: positions can breach warning levels (-5% for crypto) and approach hard stops (-8% for crypto) when no protective orders are active. The stop_monitor correctly flags this as a system failure.

**Crypto Stop Thresholds from crypto-stop-thresholds.md:**
- -5% warning level
- -8% hard stop threshold