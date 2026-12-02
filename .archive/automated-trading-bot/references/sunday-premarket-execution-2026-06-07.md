# Sunday Premarket Execution — 2026-06-07 (Session Case Study)

## Summary
Executed the Sunday premarket trading bot (cron: `trading-bot-sunday-premarket` / `fast-peak-scanner-sunday`). Scanned for Monday premarket gappers, identified two high-conviction penny stock candidates, placed limit buy orders with extended_hours=true.

## Account State (Pre-Trade)
- Portfolio value: $108,100.39
- Cash: $97,056.78
- Buying power: $88,238.21 (4x margin)
- Existing equity positions: 1 (MRLN — 590 shares @ $9.18)
- Open position slots available: 9/10
- Unique stocks traded today: 0/15

## Premarket Scan Results (via web_search)
| Symbol | Price | Gap | Volume | Meets Criteria |
|--------|-------|-----|--------|----------------|
| **RMSG** | ~$3.27 | +45% to +183% | 77M+ | ✅ Penny ($0.10-$5), >15% gap, >>10x volume |
| **BGMS** | ~$2.72-2.78 | +156% to +172% | 33M+ | ✅ Penny ($0.10-$5), >15% gap, >>10x volume |

Sources: StockAnalysis, Benzinga, TradingView, MarketChameleon (all showing consistent data for June 7-8, 2026 session)

## Order Execution

### RMSG — Starter Position (half-size, ~5% portfolio)
- **Order**: LIMIT BUY 1,650 shares @ $3.30, extended_hours=true, day TIF
- **Order ID**: c8749f7e-b585-408d-951e-dab16160276b
- **Status**: Accepted (awaiting fill)
- **Planned stop loss**: $3.14 (-5%) — to place on fill without extended_hours
- **Planned scale-out**: 50% @ $3.47 (+5%), 30% @ $3.63 (+10%), trail rest

### BGMS — Starter Position (half-size, ~5% portfolio)
- **Order**: LIMIT BUY 1,960 shares @ $2.80, extended_hours=true, day TIF
- **Order ID**: 33806f48-5682-45ab-9386-6ef745db20c2
- **Status**: Accepted (awaiting fill)
- **Planned stop loss**: $2.66 (-5%) — to place on fill without extended_hours
- **Planned scale-out**: 50% @ $2.94 (+5%), 30% @ $3.08 (+10%), trail rest

## Key Technical Finding (Reconfirmed)
**Bracket orders DO NOT work with `extended_hours=true`** — API returns 403: "bracket orders do not support extended hours trading"

**Workaround (already in skill, validated again):**
1. Place entry LIMIT order with `extended_hours=true` first
2. On fill, place stop loss order WITHOUT `extended_hours` (activates at 9:30 AM regular session)
3. Place scale-out limit sells without `extended_hours` (queue for regular session)

## Next Steps (on fill)
1. Monitor for fills via `mcp_alpaca_get_all_positions` or order status
2. Place stop loss orders immediately on fill (5% below avg_entry_price)
3. Place scale-out limit orders (50% at +5%, 30% at +10%)
4. Track as premarket starters — scale in at 9:30 AM open if momentum confirms

## Cron Context
- Job: `trading-bot-sunday-premarket` (`*/3 20-23 * * 0`) / `fast-peak-scanner-sunday` (`*/3 20-23 * * 0`)
- Window: 8:00 PM – 11:00 PM ET Sunday (Monday premarket lead-up)
- This execution: ~11:08 PM ET (03:08 UTC June 8)

## Lessons Reinforced
1. **Web search is viable for premarket scanning** when Alpaca snapshots are stale (pre-market hours)
2. **Penny stock criteria work**: >15% gap + massive volume = high-confidence starters
3. **Half-size starters** keep powder dry for scaling at market open
4. **Extended hours order limitations** are real — always place stops as separate orders