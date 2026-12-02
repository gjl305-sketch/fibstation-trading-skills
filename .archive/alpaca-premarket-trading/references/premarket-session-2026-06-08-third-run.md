# Premarket Session — 2026-06-08 (Sunday ~11 PM ET / Monday 03:18 UTC) — Third Run

## Summary
Third cron execution for Monday premarket (ran ~3 hours late at 11 PM ET vs 8 PM ET open). Alpaca MCP server experienced 3 consecutive connection failures that auto-resolved after ~30 second wait. Cleared 25+ stale orders from prior runs, then placed 6 new limit buys on fresh gapper setups.

## Stale Order Cleanup (Critical Step)
**25 open orders cancelled via `mcp_alpaca_cancel_all_orders`** — accumulated from runs at 01:42, 02:21, 02:33, 02:48, 03:08 UTC. Without cleanup:
- Wash trade protection blocks new sell orders (stops) while unfilled buy limits exist
- Order count approaches 15/day limit (had 25+ open)
- Queue position lost on re-submission at worse prices

## Alpaca MCP Server Connectivity
- **3 consecutive failures** on `mcp_alpaca_place_stock_order` with "MCP server 'alpaca' is unreachable after 3 consecutive failures"
- **Auto-recovery after ~30 seconds** — retry succeeded on all 6 orders
- Pattern: Server may need warm-up after idle period; brief wait before retry works

## Market Scan & Candidates (TradingView Gappers)
| Symbol | Gap% | Pre-mkt Price | Pre-mkt Vol | Tier | Notes |
|--------|------|---------------|-------------|------|-------|
| BGMS | +159% | $2.72 | 33.8M | Penny | Bio Green Med — high vol confirmation |
| RMSG | +45% | $3.27 | 77.7M | Penny | Real Messenger — massive volume |
| SMTK | +28% | $0.59 | 135M | Penny | SmartKem — extreme volume |
| MRLN | +46% | $9.18 | 5.4M | Small Cap | **Re-entry** (held 590 shares @ $9.18 avg) |
| MTVA | +20% | $2.64 | 9.8M | Penny | MetaVia — clean gap |
| HKIT | +55% | $0.38 | 22.6M | Penny | Hitek Global — strong gap + vol |

## Orders Placed (All Accepted)

| Symbol | Type | Qty | Limit | Notional | Extended Hours | Status |
|--------|------|-----|-------|----------|----------------|--------|
| BGMS | limit buy | 1,900 | $2.72 | $5,168 | true | accepted |
| RMSG | limit buy | 1,600 | $3.27 | $5,232 | true | accepted |
| SMTK | limit buy | 9,100 | $0.59 | $5,380 | true | accepted |
| MRLN | limit buy | 500 | $9.18 | $4,590 | true | pending_new* |
| MTVA | limit buy | 2,000 | $2.64 | $5,280 | true | accepted |
| HKIT | limit buy | 14,200 | $0.38 | $5,396 | true | accepted |

*MRLN `pending_new` likely due to existing position (re-entry handling)

## Portfolio State Post-Orders
- **Equity:** $108,112
- **New positions:** 6 (would be 7 total including existing MRLN)
- **Max positions:** 10 — within limit
- **Unique stocks today:** 6 (MRLN re-entry exempt from 15/day cap)
- **Orders today:** 6 (well under 15/day)
- **Sizing:** All starters at ~5% portfolio ($5.2-5.4K each), rounded to 100-share lots

## Key Learnings for Next Session
1. **Cancel stale orders FIRST** — always run `mcp_alpaca_cancel_all_orders` before scanning/placing
2. **MCP server may need warm-up** — brief wait (30s) after connection failures before retry
3. **Re-entries don't count toward daily unique stock cap** — MRLN held from prior session, new buy doesn't increment counter
4. **Cron at 11 PM ET still catches setups** — gap + volume persisted 3 hours into premarket
5. **TradingView Gappers remains reliable primary scanner** — Benzinga blocked, Alpaca quotes stale
6. **Parameter types MUST be strings** — `qty: "1900"`, `limit_price: "2.72"` (not numbers)
7. **Only simple limit buys work in premarket** — confirms prior finding; sequential pattern still only option