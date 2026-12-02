# Premarket Session Log — 2026-06-07 Late Run (~11 PM ET, 3 Hours After Premarket Open)

## Account State (Pre-Session)
- Portfolio: $108,118.21
- Cash: $97,056.78
- Buying Power: $88,287.77 (daytrading)
- Existing Positions: 5 crypto + MRLN (1 equity) — 6/10 positions
- Daytrades: 0 / 5 (PDT: false)
- Unique stocks today: 1/15 (MRLN) | Orders today: 0/15

## Alpaca Clock Status (22:56 EDT)
- Market: **CLOSED** (is_open: false)
- Next open: 2026-06-08T09:30:00-04:00 (Monday 9:30 AM ET)
- Next close: 2026-06-08T16:00:00-04:00
- **Implication**: Sunday 8 PM ET premarket session may not be fully supported for order placement via Alpaca

## Scanner Sources & Access Issues
| Source | Status | Notes |
|--------|--------|-------|
| Benzinga Premarket | **BLOCKED** | Cloudflare rate limit (Error 1015) - bot detection |
| TradingView Gappers | Working | Required tab navigation (Gappers vs Gainers vs Most Active) |
| TradingView Most Active | Working | Same table, different sort |
| Alpaca get_most_active_stocks | Stale data | Shows Fri Jun 5 regular session volume (not premarket) |
| Alpaca get_stock_latest_quote | **Stale** | Returns Fri Jun 5 8:00 PM quotes, not live premarket |
| mcp_alpaca_get_market_movers | Failed | Requires `market_type: "stocks"` parameter |

## Scanner Results (TradingView Gappers Tab - ~11 PM ET)

| Symbol | Company | Pre-mkt Gap% | Pre-mkt Price | Pre-mkt Chg% | Pre-mkt Vol | Prev Close (reg) | Spread (Alpaca Fri) |
|--------|---------|--------------|---------------|--------------|-------------|------------------|---------------------|
| **RMSG** | Real Messenger Corp | **+45.45%** | $3.27 | **+197.27%** | 77.73M | $2.25* | ~2.5% ✓ |
| **BGMS** | Bio Green Med Solution | **+159.43%** | $2.72 | **+156.60%** | 33.81M | $1.05* | ~1.8% ✓ |
| **STI** | Solidion Technology | **+16.78%** | $42.90 | **+88.90%** | 8.74M | $35.72* | **~29% ✗** |
| SMTK | SmartKem | ~24% | $0.74 | +80.3% | ~1.2M | ~$0.33 | No ask ✗ |
| BESS | Bimergen Energy | ~6% | $5.10 | +56.4% | ~137K | ~$3.26 | **~26% ✗** |
| DEVS | DevvStream | ~10% | $0.67 | +50.9% | ~18M | ~$0.44 | **~25% ✗** |
| BBCP | Concrete Pumping | N/A | $11.32 | +41.9% | ~154K | ~$7.98 | **~25% ✗** |
| MASK | 3 E Network | N/A | $4.86 | N/A | N/A | ~$3.34 | **~29% ✗** |

*Prev close estimated from gap% and premarket price; Alpaca quotes are stale (Fri 8PM)

## Critical Analysis

### Only 2 Names Pass Spread + Volume Tests: RMSG & BGMS
- Both have tight premarket spreads (<3%) and massive volume (>10M)
- **BUT**: Both already ran parabolically (+197% and +156% total chg from prev close)
- The "first push" happened at 8 PM ET premarket open — **3 hours ago**

### Rule Application: "Don't Chase"
> **Quick flip rule**: "Gap up 10%+ with volume = scalp permission: Ride first push, get out"
> **Don't chase rule**: "If it runs without you, wait for pullback or skip"

**Application**: The 10%+ gap happened at 8 PM. At 11 PM, these are extended moves, not entry setups. No pullback observed in TradingView data.

### STI (Solidion) — Failed Spread Test
- ~29% spread (ask $40.59, bid $30.36 per Alpaca stale quote)
- Not tradable in premarket even if gap criteria met

### Other Names — All Failed Spread/Liquidity
- Spreads 25-29% across the board
- Wide spreads = no edge for limit orders, high slippage risk

## No Orders Placed

**Result**: 📭 No premarket setups yet. Quality over quantity.

## Key Lessons — NEW for This Session

1. **Sunday 8 PM ET Cron Timing** — The cron runs at 8 PM ET but this execution was ~11 PM ET (3 hours late). By then, the "first push" gap moves have already extended significantly.

2. **Alpaca Premarket Quote Freshness** — `mcp_alpaca_get_stock_latest_quote` returned quotes timestamped **Fri Jun 5 20:00-20:59 ET** — nearly 48 hours stale. Not usable for live premarket limit pricing.

3. **Benzinga Cloudflare Block** — Benzinga now aggressively blocks automated access (Error 1015). Need alternative scanner or accept TradingView as primary.

4. **TradingView Tab Selection Matters** — 
   - **Gappers tab**: True gap% (prev close → premarket open) — USE THIS
   - **Gainers tab**: % change from prev close (includes afterhours drift) — AVOID
   - **Most Active tab**: Volume sort — supplementary
   - **Pre-market gap tab**: Same as Gappers but may have different sort

5. **Spread Data from Alpaca is Stale in Premarket** — The bid/ask from Alpaca quotes reflects last regular/extended session, not live premarket. Actual premarket spreads may differ (TradingView doesn't show spreads).

6. **Most Active Stocks Endpoint = Regular Session** — `mcp_alpaca_get_most_active_stocks` shows Fri Jun 5 regular session data (NOTV 1.06B vol, SOXS 972M, RMSG 199M). Not premarket volume.

7. **mcp_alpaca_get_market_movers Requires market_type** — Must pass `market_type: "stocks"` explicitly. Calling without args returns "invalid market type" 400 error.

8. **Re-entries Don't Count Toward 15/Day** — MRLN already held from prior session doesn't increment the unique stock counter for today.

9. **Penny Circuit Breaker Still Active** — 0 penny losses so far. BGMS/RMSG would count as 2 new penny positions if entered.

10. **Chronological Reality Check** — At 11 PM ET Sunday:
    - Regular market opens in ~10.5 hours (9:30 AM Monday)
    - Premarket "first push" was 3 hours ago
    - Extended hours liquidity stable but volume tapering
    - Best setups are **pullback entries** or **wait for Monday open**

## Actionable Adjustment for Future Runs
- **Run cron at 8:05 PM ET sharp** (not 11 PM) to catch first push
- **Add pullback detection**: Scan for stocks that gapped 10%+ at 8 PM, then pulled back 20-40% from premarket high with volume holding
- **Use TradingView Gappers as primary scanner** (Benzinga unreliable)
- **Don't trust Alpaca quotes for premarket pricing** — use TradingView premarket price for limit, verify spread via Level 2 if available
- **If cron runs late (>9 PM ET)**: Skip chase entries, only consider pullbacks or wait for regular session
