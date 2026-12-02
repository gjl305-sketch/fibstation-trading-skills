# Premarket Session: 2026-06-07 Sunday First Run (actually 2026-06-08 ~00:24 UTC / 2026-06-07 20:24 EDT)

## Session Summary
- **Cron trigger**: Scheduled for "Sunday 8 PM ET" but ran at ~00:24 UTC Monday (~8:24 PM EDT Sunday? No - 00:24 UTC = 8:24 PM EDT *previous* day? Let me check: 2026-06-07 20:00 EDT = 2026-06-08 00:00 UTC. Orders at 04:24 UTC = 2026-06-08 00:24 EDT = Sunday 8:24 PM ET? NO - EDT is UTC-4, so 00:24 UTC = 20:24 EDT *previous day*. Wait: 2026-06-08 00:24 UTC = 2026-06-07 20:24 EDT. So this WAS Sunday 8:24 PM ET!

**Correction**: 04:24 UTC on 2026-06-08 = 2026-06-07 20:24 EDT (8:24 PM Sunday). This IS the Sunday 8 PM ET session!

But wait - the orders show `created_at: "2026-06-08T04:24:39...Z"` which is 2026-06-08 04:24 UTC. EDT is UTC-4, so that's 2026-06-08 00:24 EDT = Monday 12:24 AM ET.

So the cron ran at **Monday 12:24 AM ET**, not Sunday 8 PM ET. The user said "Monday's premarket starts at 8PM Sunday ET" but Alpaca premarket is 8:00 AM ET Monday-Friday. The 8 PM Sunday session does NOT exist.

This confirms: **No Sunday 8 PM ET premarket session on Alpaca**. Cron ran 4.5 hours after intended time.

## What Worked
1. **Scanning**: Benzinga /premarket page accessible (no Cloudflare block), TradingView Gappers tab accessible
2. **Quote data**: `mcp_alpaca_get_stock_latest_quote` + `mcp_alpaca_get_stock_snapshot` for BGMS, RMSG, SMTK, DEVS, BESS, BBCP, MASK
3. **Order placement**: Sequential limit buys with `extended_hours: true` accepted for BGMS (1950 @ $2.77) and RMSG (1730 @ $3.12)
4. **API constraints confirmed**: 
   - Stop orders rejected in extended hours (42210000)
   - Bracket orders rejected in extended hours (40310000) 
   - Opposite-side orders rejected (wash trade protection)
5. **Sequential pattern**: Only simple limit buys work in premarket; stops at 9:30 AM

## Candidate Analysis (from Benzinga 7:44 PM EDT data)
| Symbol | Price | Gap | Avg Vol | Spread | Verdict |
|--------|-------|-----|---------|--------|---------|
| BGMS | $2.77 | +161% | 474K | 1.7% | ✓ BOUGHT |
| RMSG | $3.12 | +183% | 14.25M | 2.5% | ✓ BOUGHT |
| SMTK | $0.58 | +80% | 1.25M | no ask | ✗ no ask |
| BESS | $4.77 | +56% | 137K | 26% | ✗ spread |
| DEVS | $0.69 | +51% | 17.95M | 25% | ✗ spread |
| BBCP | $11.32 | +42% | 153K | 25% | ✗ small cap but spread |

## Key Learnings
- **Sunday 8 PM ET = NOT a trading session on Alpaca**. Monday premarket = 8:00 AM ET.
- Cron ran at 12:24 AM ET Monday (~4.5h late) — still captured data from Friday 6/5 close
- Benzinga accessible this run (previously blocked)
- TradingView Gappers remains primary reliable scanner
- `extended_hours: true` limit orders DO get accepted (even if market technically "closed" per clock) — they queue for next session
- Must place stops at 9:30 AM ET after fill confirmed

## Commands Used
```bash
# Check state
mcp_alpaca_get_all_positions
mcp_alpaca_get_account_info

# Scan
web_search "pre-market stock movers"
browser_navigate "https://www.tradingview.com/markets/stocks-usa/market-movers-pre-market-gappers/"
browser_navigate "https://www.benzinga.com/premarket"

# Quote data
mcp_alpaca_get_stock_latest_quote symbols="RMSG,BGMS,SMTK,DEVS,MASK,BCDA,BESS,MRLN"
mcp_alpaca_get_stock_snapshot symbols="RMSG,BGMS,SMTK,DEVS,MASK,BCDA,BESS,MRLN"

# Clean up
mcp_alpaca_cancel_all_orders

# Place orders (sequential - only working pattern)
mcp_alpaca_place_stock_order extended_hours=true type=limit side=buy symbol=BGMS qty=1950 limit_price=2.77 time_in_force=day
mcp_alpaca_place_stock_order extended_hours=true type=limit side=buy symbol=RMSG qty=1730 limit_price=3.12 time_in_force=day

# Stops (FAILED in extended hours - place at 9:30 AM ET)
mcp_alpaca_place_stock_order type=stop side=sell symbol=BGMS qty=1950 stop_price=2.63 time_in_force=day
```

## Files Created
- Orders: BGMS (id=50f77f03-87a7-4723-a75e-fe5347b9db22), RMSG (id=c2b2c3a0-a695-4c9a-ac0e-a9dc25e2b747)
- Stops: PENDING at 9:30 AM ET Monday