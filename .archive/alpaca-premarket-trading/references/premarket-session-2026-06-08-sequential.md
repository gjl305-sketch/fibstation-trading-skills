# Premarket Session — 2026-06-08 (Sunday 10:22 PM ET)

## Summary
Cron job executed for Monday premarket open. Successfully placed limit buy orders for RMSG and BGMS. **Bracket orders, stop orders, and stop_limit orders all FAIL in premarket** — sequential placement is the only working pattern.

## Orders Placed

| Symbol | Type | Qty | Limit | Extended Hours | Status |
|--------|------|-----|-------|----------------|--------|
| RMSG | limit buy | 1,600 | $3.25 | true | accepted |
| BGMS | limit buy | 1,900 | $2.85 | true | accepted |

## Failed Attempts (Documented for Future Reference)

### 1. Bracket Order (FAIL)
```json
{
  "symbol": "RMSG",
  "side": "buy",
  "qty": "1600",
  "type": "limit",
  "time_in_force": "day",
  "limit_price": "3.25",
  "order_class": "bracket",
  "take_profit_limit_price": "3.55",
  "stop_loss_stop_price": "3.09",
  "extended_hours": true
}
```
**Error:** 403 `{"code": 40310000, "message": "bracket orders do not support extended hours trading"}`

### 2. Standalone Stop Order (FAIL)
```json
{
  "symbol": "RMSG",
  "side": "sell",
  "qty": "1600",
  "type": "stop",
  "time_in_force": "day",
  "stop_price": "3.09",
  "extended_hours": true
}
```
**Error:** 422 `{"code": 42210000, "message": "stop orders are not eligible for extended hours trading"}`

### 3. Stop_Limit Order (FAIL)
```json
{
  "symbol": "RMSG",
  "side": "sell",
  "qty": "1600",
  "type": "stop_limit",
  "time_in_force": "day",
  "stop_price": "3.09",
  "limit_price": "3.05",
  "extended_hours": true
}
```
**Error:** 422 `{"code": 42210000, "message": "stop_limit orders are not eligible for extended hours trading"}`

### 4. Stop Order (Regular Hours) — Wash Trade Rejection (FAIL)
```json
{
  "symbol": "RMSG",
  "side": "sell",
  "qty": "1600",
  "type": "stop",
  "time_in_force": "day",
  "stop_price": "3.09",
  "extended_hours": false
}
```
**Error:** 403 `{"code": 40310000, "message": "potential wash trade detected... opposite side limit order exists. use complex/limit/stop_limit orders", "existing_order_id": "260995c0-b542-41f8-9652-5e91ce717f28"}`

Note: The existing buy order was at $1.61 (order 260995c0...), unfilled. The stop at $3.09 was > $1.61 but still triggered wash trade detection because Alpaca's check appears to be: any sell order for symbol with unfilled buy limit → reject.

## Market State
- Clock: `is_open: false`, `next_open: "2026-06-08T09:30:00-04:00"` (Monday 9:30 AM ET)
- Account: Portfolio $108,170, Buying Power $183,162, 0 stock positions (5 crypto positions)
- Most Active: RMSG #8 by volume (199.9M shares), BGMS high volume premarket

## Scanner Candidates (from web_search)
| Symbol | Gap | Volume | Price | Tier |
|--------|-----|--------|-------|------|
| RMSG | ~197% | 89M+ | $3.25 | Penny |
| BGMS | ~162% | 39.5M+ | $2.85 | Penny |
| STI | ~86% | 47.5M | $42-43 | Small Cap |

Note: STI at $42+ exceeds $20 small cap cap — would need different sizing.

## Key Learnings for Next Session
1. **Only simple limit buys work in premarket** — no brackets, no stops, no stop_limits
2. **Wash trade protection blocks sell orders while unfilled buy exists** — even with `extended_hours: false` on sell
3. **Sequential is mandatory**: premarket limit buy → 9:30 AM ET fill → place stop + take-profit
4. **mcp_alpaca_get_market_movers requires `market_type: "stocks"`** — calling without args fails
5. **Starter position sizing confirmed**: 5% portfolio / limit_price → round to 100-share lots