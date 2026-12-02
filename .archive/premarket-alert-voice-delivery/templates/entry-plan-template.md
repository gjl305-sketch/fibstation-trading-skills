# Entry Plan Template (Ross Cameron)

## Standard Entry Plan Format

Per setup, the alert includes this exact structure:

```
📋 ENTRY PLAN:
  Entry: $[ENTRY] ([SHARES] shares)
  Stop: $[STOP] (-3.5%)
  T1: $[T1] (+8%) — sell 50%
  T2: $[T2] (+10%) — trail stop
  T3: $[T3] (+15%) — exit
```

## Calculation Rules

| Parameter | Formula | Rule |
|-----------|---------|------|
| Entry | Current price | From scanner |
| Shares | `int(portfolio * 0.10 / entry)` | 10% position size |
| Stop | `entry * 0.965` | Hard stop -3.5% |
| T1 | `entry * 1.08` | +8% — sell half |
| T2 | `entry * 1.10` | +10% — trail at +3% |
| T3 | `entry * 1.15` | +15% — exit all |

## Rounding

- Prices: 2 decimal places (`round(x, 2)`)
- Shares: Integer (no fractional on Alpaca free tier)
- Stop/T1/T2/T3: Calculate from raw entry, then round

## Verification Checklist

- [ ] Stop is exactly -3.5% from entry
- [ ] T1 is exactly +8% from entry
- [ ] T2 is exactly +10% from entry
- [ ] T3 is exactly +15% from entry
- [ ] Shares = 10% of portfolio / entry (rounded down)
- [ ] Never widen stop — hard rule
- [ ] Trail activates at T2 (+10%)
- [ ] 5-minute legs max — exit by T3 or time