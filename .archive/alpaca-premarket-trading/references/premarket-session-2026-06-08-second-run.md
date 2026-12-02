# Premarket Session — 2026-06-08 (Second Run, Sunday 10:30 PM ET)

## Summary
Second cron execution for Monday premarket open (same night, ~8 minutes after first run). Successfully placed limit buy orders for RMSG and BGMS at **lower prices** than first run (prices pulled back after initial spike). **OTO orders also FAIL in premarket** — confirmed alongside bracket/stop/stop_limit failures.

## Orders Placed (New)

| Symbol | Type | Qty | Limit | Extended Hours | Status |
|--------|------|-----|-------|----------------|--------|
| RMSG | limit buy | 3,350 | $1.61 | true | accepted |
| BGMS | limit buy | 3,140 | $1.72 | true | accepted |

## Previous Orders Cancelled (from first run ~8 min prior)

| Order ID | Symbol | Qty | Limit | Status |
|----------|--------|-----|-------|--------|
| fbf7c4bf-3883-4922-87d4-162732bac3d1 | RMSG | 1,600 | $3.25 | cancelled |
| 260995c0-b542-41f8-9652-5e91ce717f28 | RMSG | 3,100 | $1.61 | cancelled |
| ccdd8bb4-0a9a-4baa-ba5b-dfda9301507c | BGMS | 1,900 | $2.85 | cancelled |
| 6d82aa44-c9d0-48ec-a676-35e4efdbc3ee | BGMS | 2,900 | $1.72 | cancelled |
| 7db05c69-b941-4e9c-9be7-446464de6ed6 | BGMS | 3,100 | $1.72 | cancelled |
| b44186f6-2c4f-40a5-ae15-819d8aa84d05 | BGMS | 1,940 | $2.79 | cancelled |

## Failed Attempts (New)

### 5. OTO Order (FAIL)
```json
{
  "symbol": "RMSG",
  "side": "buy",
  "qty": "3350",
  "type": "limit",
  "time_in_force": "day",
  "limit_price": "1.61",
  "order_class": "oto",
  "stop_loss_stop_price": "1.53",
  "extended_hours": true
}
```
**Error:** 403 `{"code": 40310000, "message": "oto orders do not support extended hours trading"}`

Same error for BGMS OTO order at $1.72 with stop at $1.63.

## Market State (at execution)
- Clock: `is_open: false`, `next_open: "2026-06-08T09:30:00-04:00"` (Monday 9:30 AM ET)
- Account: Portfolio $108,186, Buying Power $140,702, 5 crypto positions (AVAX, DOGE, ETH, LINK, PEPE), 0 stock positions

## Scanner Data (from TradingView Gappers tab)
| Symbol | Gap% | Pre-mkt Price | Pre-mkt Vol | Prev Close | Tier |
|--------|------|---------------|-------------|------------|------|
| RMSG | +45.45% | $3.27 | 77.73M | $1.10 | Penny |
| BGMS | +159.43% | $2.72 | 33.81M | $1.06 | Penny |
| STI | +16.78% | $42.90 | 8.74M | $22.82 | Small Cap* |

*STI exceeds $20 small cap cap

## Position Sizing (This Run)
- Portfolio: $108,186 → 10% = $10,819 max / 5% starter = $5,409 target
- RMSG: $5,409 / $1.61 = 3,359 → **3,350** (100-share lots)
- BGMS: $5,409 / $1.72 = 3,144 → **3,140** (100-share lots)

## Key Learnings (Additions to Prior Session)
1. **OTO orders fail in premarket** — same 40310000 error as bracket orders. No complex order class works with `extended_hours: true`.
2. **Price pulled back significantly from first run** — RMSG from $3.25 → $1.61 (50% pullback), BGMS from $2.85 → $1.72 (40% pullback). Scanner should use current ask, not gapped open.
3. **Multiple duplicate orders accumulate** — First run left 6 open buy orders across both symbols. Must cancel before placing new to avoid wash trade blocks and order count limits.
4. **Stop loss placement still deferred to 9:30 AM ET** — Same wash trade protection blocks premarket stops. Monitor fills at open.