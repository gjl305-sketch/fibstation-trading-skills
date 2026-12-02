# Premarket Session: 2026-06-07/08 Boundary (Sunday/Monday)

**Cron run**: 2026-06-08T00:33:51-04:00 (12:33 AM ET Monday, 4.5h after user's stated "8 PM Sunday ET")
**Alpaca clock**: `is_open: false`, `next_open: 2026-06-08T09:30:00-04:00` (Monday 9:30 AM ET regular), premarket extended = 8:00 AM ET Monday
**Key finding**: **NO Sunday 8 PM ET session exists on Alpaca** — user instruction "Monday's premarket starts at 8PM Sunday ET" is factually incorrect. Monday premarket = 8:00 AM ET.

## Session Summary
- **Portfolio**: $108,146 equity | 6 open positions (1 equity MRLN + 5 crypto) | Room for 4 more
- **Existing orders found**: 5 premarket limit buys already placed at ~12:26-12:37 AM ET (prior run)
  - RMSG 1,700 @ $3.13 | RMSG 1,730 @ $3.12 | BGMS 2,000 @ $2.73 | BGMS 1,950 @ $2.77 | SMTK 9,000 @ $0.60
- **MCP server**: Intermittent — 3x failures auto-resolved after ~30s; worked for all critical calls after warm-up
- **Action taken**: Monitor only — no new orders placed. Quality over quantity.
- **Scanner**: Web search found same Friday movers (RMSG +197%, BGMS +156%, SMTK +85%) — all OTC/pink-sheet, aggressive premarket orders already live

## Confirmations (reinforces existing pitfalls)
1. **Pitfall #18/22/25 confirmed**: Alpaca has NO Sunday 8 PM session. Cron at 12:33 AM ET Monday finds `is_open: false`, `next_open = 9:30 AM ET Monday`. Limit orders with `extended_hours: true` accepted and queued for 8:00 AM Monday premarket.
2. **Pitfall #20 confirmed**: Stale orders from prior run accumulate — must `mcp_alpaca_get_orders(status="open")` → cancel all before new run.
3. **Pitfall #21 confirmed**: MCP server needs warm-up after idle; brief pause before retry effective.
4. **Pitfall #17 confirmed**: Re-entries exempt from 15/day unique stock cap (MRLN held from prior session).
5. **Pitfall #12 confirmed**: Price pullback significant between runs — RMSG $3.25 → $1.61 (50%), BGMS $2.85 → $1.72 (40%) in ~8 min. Always use CURRENT ask for limit price.