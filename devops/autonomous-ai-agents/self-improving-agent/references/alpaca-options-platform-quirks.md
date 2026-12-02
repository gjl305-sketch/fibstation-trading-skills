# Alpaca Platform Quirks & Options Data Access

## Paper Account Endpoint Limitations (2026-06-13)

Alpaca paper accounts have inconsistent data access across endpoints:

| Endpoint | Paper Access | Live Access | Notes |
|----------|-------------|-------------|-------|
| `/v2/stocks/trades/latest` | ✅ Works | ✅ Works | Best for underlying price |
| `/v2/stocks/bars/latest` | ❌ 403 Forbidden | ✅ Works | Paper accounts blocked |
| `/v2/stocks/quotes/latest` | ❌ 403 Forbidden | ✅ Works | Paper accounts blocked |
| `/v2/stocks/snapshots` | ❌ 403 Forbidden | ✅ Works | Paper accounts blocked |
| `/v1beta1/options/snapshots/{UL}` | ✅ Works | ✅ Works | Options data available on paper |
| `/v2/options/contracts` | ❌ 404 Not Found | ✅ Works | Endpoint path may differ |

**Workaround for underlying price on paper**:
1. Try `/v2/stocks/trades/latest` first (works on paper)
2. Fallback to Yahoo Finance: `https://query1.finance.yahoo.com/v8/finance/chart/{SYMBOL}?range=1d&interval=1d`
3. Last resort: derive from deepest ITM option strike in the chain (unreliable for LEAPS)

## Options Snapshots Pagination

The `/v1beta1/options/snapshots/{UL}` endpoint returns max 1000 contracts per page. For full chain coverage:

```python
all_snaps = {}
url = f"{base}/v1beta1/options/snapshots/{UL}?feed=indicative&limit=1000"
for _ in range(5):  # max 5 pages = 5000 contracts
    data = api_get(url)
    all_snaps.update(data.get("snapshots", {}))
    token = data.get("next_page_token")
    if not token: break
    url = f"{base}/v1beta1/options/snapshots/{UL}?feed=indicative&limit=1000&page_token={token}"
```

**Feed types**: `indicative` (free, delayed) vs `opra` (paid, real-time). Paper accounts use `indicative`.

## OCC Option Symbol Parsing

Format: `QQQ260620C00490000`
- `QQQ` = underlying
- `260620` = expiry (YYMMDD) → 2026-06-20
- `C` = call (P = put)
- `00490000` = strike × 1000 → $490.00

```python
import re
m = re.match(r'([A-Z]+)(\d{6})([CP])(\d{8})', symbol)
ul, exp_str, typ, strike_str = m.groups()
strike = int(strike_str) / 1000
```

## Stop-Loss Time-In-Force Critical

**Bug pattern**: Placing stops with `time_in_force: "day"` causes them to expire at market close. If a position is entered during extended hours, the stop won't protect overnight.

**Fix**: Always use `time_in_force: "gtc"` for protective stops. This includes:
- Entry stops (placed with the buy order)
- Mandatory stop-loss checks (monitoring section)
- Trailing stops
- Breakeven stops

**EOD cleanup exception**: The final sell order at 3:50 PM should use `"day"` since it's the exit itself.

## EOD Cleanup Must Cancel Orders First

Stop-loss orders LOCK the account's buying power. If you try to place a market sell while a stop exists for the same symbol, Alpaca may reject it or create conflicts.

**Correct EOD sequence**:
```python
# 1. Cancel ALL open orders for this symbol
open_orders = api_get(f"/v2/orders?status=open&symbols={sym}")
if isinstance(open_orders, list):
    for o in open_orders:
        api_delete(f"/v2/orders/{o['id']}")

# 2. THEN place the market sell
api_post("/v2/orders", {
    "symbol": sym, "qty": str(qty), "side": "sell",
    "type": "market", "time_in_force": "day"
})
```
