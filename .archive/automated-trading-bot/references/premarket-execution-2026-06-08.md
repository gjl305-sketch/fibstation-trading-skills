# Pre-Market Execution Case Study — 2026-06-08 (Monday 04:46 AM ET)

## Session Context
- **Trigger**: Agent-driven cron run (pre-market monitor)
- **Account**: Paper PA3KYCQ9AO80, $107K equity, 4× margin
- **Time**: 04:46 AM ET (ultra-early, before traditional pre-market)
- **Data Sources**: Alpaca IEX feed (positions, quotes, snapshots), no Tradier (TRADIER_TOKEN missing)

## Market Conditions
| Symbol | Gap % | Rel Vol | Bid | Ask | Spread | P&L | Action |
|--------|-------|---------|-----|-----|--------|-----|--------|
| BGMS | +43.4% | 19.6× | 1.69 | 1.72 | 1.74% | -9.5% | STOP LOSS FILLED |
| RMSG | +62.7% | — | 1.57 | 1.61 | 2.48% | -17.5% | LIMIT SELL @ 1.57 (ext) |
| SMTK | +27.6% | — | 0.36 | 0.00 | 0% | +25.4% | SCALE-OUTS PLACED |
| SNBR | +33.9% | — | 0.40 | 0.54 | 25.4% | — | No MACD data |
| STAK | +19.9% | — | 4.05 | 0.00 | 0% | — | No MACD data |
| MRLN | +19.4% | — | 7.41 | 0.00 | 0% | -2.5% | STOP PLACED @ 8.72 |

## MACD Filter Status
- **Tradier unavailable** (TRADIER_TOKEN missing)
- **Alpaca IEX bars**: 0 bars for 12/15 small-cap symbols
- **Only BGMS** had sufficient IEX history for MACD: BULLISH, Hist=RISING, OK=True
- **Result**: MACD filter effectively disabled for small caps

## Actions Taken
1. **BGMS**: Market stop loss filled (-9.5% loss, position closed)
2. **RMSG**: Canceled market order → placed limit sell @ 1.57 (bid) with `extended_hours=true`
3. **SMTK**: Placed 50% scale-out @ 0.54, 30% scale-out @ 0.54, trail stop @ 0.53
4. **MRLN**: Placed -5% stop loss @ 8.72 (no extended_hours)
5. **No new entries**: Order limit (98+ vs 15), penny breaker (2 losses), max positions (10/10)

## Circuit Breakers
- **Penny Breaker TRIGGERED**: BGMS (-9.5%), RMSG (-17.5%) → no more penny entries
- **3-Loss Rule**: 2 positions >5% loss (need 3 for 2h pause)
- **Daily Loss**: -0.28% (3.55% buffer to -3% liquidation)

## Key Lessons
1. **Tradier is critical for small-cap MACD** — Alpaca IEX feed has huge gaps
2. **Ultra-early pre-market (4:00-5:00 AM) requires different rules** — don't chase spike, wait for pullback
3. **Extended hours stop losses need limit orders** — market/stop orders rejected by Alpaca
4. **Order limit coordination broken** — multiple crons placing orders independently
5. **Penny breaker works but needs reset logic** — currently permanent for session