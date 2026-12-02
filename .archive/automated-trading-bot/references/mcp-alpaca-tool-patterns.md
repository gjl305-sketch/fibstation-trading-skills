# MCP Alpaca Tool Patterns & Quirks

## Critical Parameter Type Requirement

**ALL numeric parameters must be passed as STRINGS** — the MCP tool schema enforces string types.

```json
// WRONG - validation error: "Input should be a valid string"
{"limit_price": 3.15, "qty": 1700, "stop_price": 2.99}

// CORRECT - all numeric values as strings
{"limit_price": "3.15", "qty": "1700", "stop_price": "2.99"}
```

Affected parameters: `limit_price`, `stop_price`, `qty`, `notional`, `trail_price`, `trail_percent`.

## Extended Hours Limitations (Alpaca API, not MCP)

| Order Type | extended_hours=true | Notes |
|------------|---------------------|-------|
| Limit buy/sell | ✅ Works | Primary entry method for premarket/after-hours |
| Stop order | ❌ 422: "stop orders are not eligible for extended hours trading" | Place without extended_hours (activates at 9:30 AM) |
| Stop-limit order | ❌ Same rejection | Use OTO for atomic entry+stop |
| Bracket order | ❌ 403: "bracket orders do not support extended hours" | Not supported at all in extended hours |
| Market order | ❌ Rejected in extended hours | Use limit only |

## Wash Trade Detection

When a limit buy order exists on a symbol, placing a **stop sell** order for the same qty is rejected:

> "potential wash trade detected... opposite side limit order exists. use complex/limit/stop_limit orders"

**Workarounds:**
1. **OTO (One-Triggers-Other) order class**: Atomic entry + stop for re-entries
   - Parent: limit buy (immediate)
   - Leg: stop sell (held until parent fills)
   - Bypasses wash trade check entirely

2. **Partitioned exits** (when position is filled):
   - Place scale-out limit sells FIRST (50%, 30% portions)
   - Then stop loss on REMAINDER shares only
   - Total held qty = limit_qty1 + limit_qty2 + stop_qty = position size

3. **Cancel entry order first**, then place stop — only works if entry hasn't filled

## Stop Order Requirements

- Stop price MUST be < current market price for sell stops (422 if >=)
- Stop orders require NO `limit_price` field (422: "stop orders require no limit price")
- Use `type: "stop"` not `type: "stop_limit"` for simple stops

## Order Cancellation

Use `mcp_alpaca_cancel_order_by_id(order_id)` — NOT `mcp_alpaca_cancel_order` (that tool doesn't exist in the MCP server).

## Premarket Scanning Workaround

**Alpaca snapshot tools return STALE CLOSE DATA during pre-market** (4AM-9:30AM ET). They show prior regular-hours close, not live premarket prices.

**Working approach (validated 2026-06-08):**
1. `web_search` for "pre-market stock movers June <date> <year> top gainers"
2. Parse results from Benzinga, StockAnalysis, TradingView for real premarket prices/volumes
3. Verify each candidate via `mcp_alpaca_get_asset(symbol)` → check `overnight_tradable` attribute
4. Check catalyst via `mcp_alpaca_get_news(symbols=[...], start="<today>T00:00:00Z")`
5. Place entry limit order with `extended_hours=true`

**Source reliability ranking:**
1. StockAnalysis premarket gainers — best volume + price combo
2. Benzinga premarket — includes catalyst explanation
3. TradingView premarket gainers — good % change data

## Crypto Position Closure — MCP Tool Limitations (2026-06-08)

**`mcp_alpaca_close_position` DOES NOT WORK for crypto positions** — all symbol formats fail:

| Symbol Format Tried | Error |
|---------------------|-------|
| `ADAUSD` | `404: symbol not found: {symbol_or_asset_id}` |
| `ADA/USD` | `404: symbol not found: {symbol_or_asset_id}` |
| `ADA` | `404: symbol not found: {symbol_or_asset_id}` |
| Asset ID `1148433b-b8b6-4f84-a3cb-c3d21afcb02b` | **MCP server unreachable after 3 failures** |

**Workaround — Use Alpaca REST API Directly:**
```bash
# Crypto symbols in REST API use SLASH format: BASE/QUOTE
curl -X DELETE "https://paper-api.alpaca.markets/v2/positions/ADA/USD" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET"
```

**Note:** The MCP `close_position` tool appears to only work for equity/stock symbols. For crypto, bypass MCP and call the REST endpoint directly with the `/`-delimited symbol.

---

## Crypto qty_available = 0 Despite Open Position (2026-06-08)

**Position response shows `qty: 971.64` but `qty_available: 0` for ADAUSD** — prevents any sell orders.

| Field | Value |
|-------|-------|
| `qty` | 971.64 |
| `qty_available` | 0 |
| `side` | long |
| `symbol` | ADAUSD |

**Likely Cause:** Recent heavy selling (10k+ ADA sold in last 6 hours per activity log) created a settlement hold. Crypto T+1 settlement may lock qty_available until next day.

**Monitor Logic Must Check:** Before placing sell/close orders:
```python
if float(position['qty_available']) < required_qty:
    # Cannot execute — alert and retry later
    alert(f"{symbol}: qty_available ({qty_available}) < required ({required_qty})")
```

---

## Session Learned: 2026-06-08 Sunday Premarket

- Placed 3 starter positions: RMSG ($3.15), BESS ($4.85), SMTK ($0.61)
- All with `extended_hours=true`, `time_in_force="day"`
- Stop losses deferred to 9:30 AM regular session (per extended hours rules)
- Portfolio: $108K, buying power: $408K, 0 stock positions at start