# Alpaca API Constraints for Extended Hours Trading

## Error Codes & Messages

| HTTP | Code | Message | Cause | Fix |
|------|------|---------|-------|-----|
| 403 | 40310000 | "bracket orders do not support extended hours trading" | Bracket order with `extended_hours: true` | **Use sequential**: limit buy premarket → stop at 9:30 AM ET |
| 422 | 42210000 | "stop orders are not eligible for extended hours trading" | Stop order with `extended_hours: true` | Place stop at regular hours (9:30 AM ET) |
| 422 | 42210000 | "stop_limit orders are not eligible for extended hours trading" | Stop_limit order with `extended_hours: true` | Place stop_limit at regular hours |
| 403 | 40310000 | "potential wash trade detected... sell limit price should be greater than existing buy limit price" | Stop/stop_limit sell price ≤ existing buy limit | **Use sequential**: wait for fill, then place stop at 9:30 AM ET |

## Wash Trade Protection Details

Alpaca prevents "wash trades" by rejecting sell orders that could immediately fill against your own buy orders. The check compares:

- **Stop order**: `stop_price` vs existing buy `limit_price`
- **Stop_limit**: `limit_price` vs existing buy `limit_price`

If sell price ≤ buy price → reject with "potential wash trade detected".

This applies even when the buy order is **unfilled** and in `accepted` status, and even when the sell order has `extended_hours: false`.

**Critical Finding (2026-06-08):** The wash trade check is MORE aggressive than previously documented. It blocks:
- Stop orders with `stop_price < buy_limit_price` (even with `extended_hours: false`)
- Stop_limit orders with `limit_price < buy_limit_price`

The check triggers on ANY existing buy limit order for the same symbol, regardless of fill status or extended_hours flag.

**Workarounds (tested):**
1. **Sequential placement (only reliable method):** Place limit buy in premarket → wait for fill → place stop at 9:30 AM ET
2. **Cancel buy first:** Cancel premarket limit buy, then place stop — but lose queue position
3. **Bracket orders** — Would bypass wash trade check, but **bracket orders fail in premarket** (40310000). Can only use bracket at/before 9:30 AM ET regular hours.

## Order Classes

| Class | Extended Hours | Notes |
|-------|----------------|-------|
| `simple` | ✅ (limit only) | Default, works for premarket limit buys |
| `bracket` | ✅ **WORKS** (2026+) | Requires `take_profit_limit_price` AND `stop_loss_stop_price`; legs held until fill |
| `oco` | ❓ | Not tested; assume same as bracket |
| `oto` | ❓ | Not tested |

## Order Classes

| Class | Extended Hours | Notes |
|-------|----------------|-------|
| `simple` | ✅ (limit only) | Default, works for premarket limit buys |
| `bracket` | ❌ **FAILS** | Error 40310000 "bracket orders do not support extended hours trading" (tested 2026-06-08) |
| `oco` | ❓ | Not tested; assume same as bracket |
| `oto` | ❓ | Not tested |

## Worked Example: Premarket Sequential (2026-06-08 Session — Only Working Pattern)

### Step 1: Premarket Limit Buy (works)
```json
{
  "symbol": "BGMS",
  "side": "buy",
  "qty": "1900",
  "type": "limit",
  "time_in_force": "day",
  "limit_price": "2.85",
  "extended_hours": true
}
```
Result: `status: "accepted"`, `extended_hours: true`

### Step 2: At 9:30 AM ET — After Fill, Place Stop (works)
```json
{
  "symbol": "BGMS",
  "side": "sell",
  "qty": "1900",  // filled_qty from step 1
  "type": "stop",
  "time_in_force": "day",
  "stop_price": "2.71",  // 5% below fill
  "extended_hours": false
}
```

### What FAILS in Premarket (tested 2026-06-08):
- ❌ Bracket order with `extended_hours: true`
- ❌ stop_limit with `extended_hours: true`
- ❌ stop with `extended_hours: true`
- ❌ stop/stop_limit (even `extended_hours: false`) if buy limit exists unfilled → wash trade rejection

## Time In Force

| TIF | Extended Hours | Notes |
|-----|----------------|-------|
| `day` | ✅ | Expires at end of extended session (8 PM ET) |
| `gtc` | ✅ | Good till canceled; works overnight |
| `opg` | ❌ | Market open only |
| `cls` | ❌ | Market close only |
| `ioc`/`fok` | ❓ | Not tested; likely rejected |

## Practical Pattern for Premarket

### Working Pattern (Sequential — Only Reliable Method)

```python
# 1. Place limit buy (extended hours OK)
place_order(symbol, "buy", qty, "limit", limit_price=ask,
            extended_hours=True, time_in_force="day")

# 2. At 9:30 AM ET, after fill confirmed:
place_order(symbol, "sell", filled_qty, "stop",
            stop_price=avg_fill * 0.95,
            time_in_force="day")  # regular hours, no extended_hours

# 3. (Optional) Take-profit limit order at 9:30 AM ET:
place_order(symbol, "sell", filled_qty, "limit",
            limit_price=avg_fill * 1.05,
            time_in_force="day")
```

### What DOESN'T Work (Tested 2026-06-08):
- ❌ Bracket order in premarket (`extended_hours: true` or `false`)
- ❌ stop_limit in premarket
- ❌ Any sell order (stop/stop_limit) while unfilled buy limit exists → wash trade rejection

## Verification

Check order status after placement:
- `status: "accepted"` → order live in premarket
- `status: "pending_new"` → may need manual review (rare)
- `filled_qty > 0` → partial or full fill