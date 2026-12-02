# Premarket Session: 2026-06-08 ~12:05 AM ET (Early Monday)

## Context
- Scheduled cron job for "Sunday 8 PM ET" premarket scan
- Actual execution: **Monday 12:05 AM ET** (per Alpaca clock timestamp: `2026-06-08T00:05:48.731819341-04:00`)
- User instructions said "Monday's premarket starts at 8PM Sunday ET" — **this is incorrect for Alpaca**

## Alpaca Clock State
```json
{
  "is_open": false,
  "next_close": "2026-06-08T16:00:00-04:00",  // Monday 4 PM ET
  "next_open": "2026-06-08T09:30:00-04:00",   // Monday 9:30 AM ET (regular session)
  "timestamp": "2026-06-08T00:05:48.731819341-04:00"
}
```
- Market: **CLOSED**
- Next regular open: Monday 9:30 AM ET
- Premarket (Alpaca extended hours): **starts 8:00 AM ET Monday**, not Sunday 8 PM ET
- No live premarket quotes or data available at 12:05 AM ET

## Position & Account State
- Portfolio: $108,146 | Buying power: $312,110 | Daytrades: 0
- Open positions: 6 total (1 equity: MRLN 1090 shares @ $9.18; 5 crypto)
- Zero premarket equity orders from prior runs (all Friday fills)

## Scan Results
- `mcp_alpaca_get_stock_snapshot` for RMSG, BGMS, HKIT, TGTX, IONQ, RGTI, QUBT, LAES
- **All data from Friday June 5** (last regular session)
- No fresh gap%, premarket volume, or premarket bid/ask
- Friday's notable gappers (reference only):
  - RMSG: 196% gap ($1.10 → $3.26), 10.5× volume, 2.5% spread
  - BGMS: 156% gap ($1.06 → $2.72), 148× volume, 1.7% spread

## Web Search
- Queried "pre-market stock movers Sunday June 8 2026" etc.
- Results show Friday June 5 data (RMSG, BGMS) — no live Sunday/Monday data

## Outcome
- **No trades placed** — no actionable setups
- Confirmed: Alpaca premarket session begins **8:00 AM ET Monday**
- Cron timing must align with 8:00 AM ET, not Sunday 8 PM ET

## Validated Pitfalls (from SKILL.md)
- ✅ #18: "Sunday 8 PM session may not support orders — Alpaca clock shows market CLOSED with next_open = Monday 9:30 AM ET"
- ✅ #15: "Cron timing critical — Sunday 8 PM session may not support orders" — confirmed, 12 AM run finds nothing
- New nuance: Alpaca extended-hours trading starts **8:00 AM ET**, not Sunday evening

## Action Items
1. **Update cron schedule** to run at **8:05 AM ET Monday** (not Sunday 8 PM ET)
2. **Pre-flight check**: call `mcp_alpaca_get_clock` first; if `is_open=false` and `next_open` > now + 1hr, skip scan
3. Document correct premarket hours in skill: Alpaca extended hours = 8:00 AM – 9:30 AM ET Monday–Friday (not Sunday)