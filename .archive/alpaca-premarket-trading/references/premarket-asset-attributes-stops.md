# Pre-Market Asset Attributes & Stop Loss Placement — 2026-06-08

## Critical Discovery: `overnight_halted` vs `overnight_tradable`

Alpaca's `GET /v2/assets/{symbol}` returns an `attributes` array that dictates **whether a stock can trade during extended hours**. This directly impacts stop loss placement strategy.

### Asset Attributes and Pre-Market Tradability

| Attribute | Pre-Market Tradable? | Stop Loss Strategy |
|-----------|---------------------|-------------------|
| `overnight_tradable` | ✅ YES | Stop with `extended_hours: true` works in pre-market |
| `overnight_halted` | ❌ NO | **Stop MUST be placed without `extended_hours` for 9:30 AM activation** |
| `fractional_eh_enabled` | Fractional shares only | Not relevant for whole-share stops |

### Session 2026-06-08 Findings

| Symbol | Attributes | Pre-Market Status | Stop Order Issue |
|--------|------------|-------------------|------------------|
| **RMSG** | `["overnight_halted"]` | **HALTED** | Limit sell at $1.00 placed — **will NOT execute pre-market**. At 9:30 AM, a proper stop @ $1.26 (-8%) or $1.30 (-5%) must be active. |
| **SMTK** | `["fractional_eh_enabled", "overnight_halted"]` | **HALTED** | Scale-outs + stop queued for 9:30 AM only. Pre-market limit orders will not fill. |
| **MRLN** | `["has_options", "overnight_tradable"]` | **TRADABLE** | Stop at $8.72 with `extended_hours: false` (regular hours) works; could also use `extended_hours: true` for pre-market protection. |

### Correct Stop Placement Logic

```python
def place_stop_loss_for_premarket(symbol, qty, entry_price, asset_attrs):
    """
    Place stop loss accounting for pre-market tradability.
    
    Args:
        asset_attrs: List from GET /v2/assets/{symbol} -> attributes
    """
    is_halted = "overnight_halted" in asset_attrs
    is_tradable = "overnight_tradable" in asset_attrs
    
    stop_price = entry_price * 0.95  # 5% stop, capped at 8%
    stop_price = max(stop_price, entry_price * 0.92)  # 8% cap
    
    if is_halted:
        # CANNOT trade pre-market — place stop for 9:30 AM regular session
        # DO NOT use extended_hours: true — it will be rejected or won't execute
        return place_order(
            symbol=symbol, side="sell", qty=qty,
            type="stop", stop_price=stop_price,
            time_in_force="day", extended_hours=False
        )
    elif is_tradable:
        # CAN trade pre-market — place stop with extended_hours for immediate protection
        return place_order(
            symbol=symbol, side="sell", qty=qty,
            type="stop", stop_price=stop_price,
            time_in_force="day", extended_hours=True
        )
    else:
        # Unknown — default to regular hours only (safer)
        return place_order(
            symbol=symbol, side="sell", qty=qty,
            type="stop", stop_price=stop_price,
            time_in_force="day", extended_hours=False
        )
```

### RMSG Case Study — System Failure

**What happened:**
- RMSG bought at $1.37 avg during pre-market (via limit orders with `extended_hours: true`)
- Asset has `overnight_halted` — **cannot trade pre-market**
- Open order: LIMIT SELL 5,080 @ $1.00 (day) — **this is NOT a stop loss**
- Current price: $1.00, P&L: -27% (-$1,880)

**Why the limit $1.00 order is wrong:**
1. It's a LIMIT order, not a STOP order — will only fill at $1.00 or better (i.e., if price RISES to $1.00)
2. Stock is halted pre-market — no pre-market fills possible
3. At 9:30 AM, if price gaps down further (e.g., to $0.80), the limit $1.00 **won't protect** — it's below current price but above gap-down price

**Correct action at 9:30 AM:**
```bash
# 1. Cancel the bogus limit order
DELETE /v2/orders/a197c692

# 2. Place proper stop for 9:30 AM activation
POST /v2/orders
{
  "symbol": "RMSG",
  "side": "sell",
  "qty": "5080",
  "type": "stop",
  "stop_price": "1.26",  # 8% cap from $1.37
  "time_in_force": "day",
  "extended_hours": false
}
```

### SMTK Scale-Outs — Also Queued for 9:30 AM

SMTK has `overnight_halted` — the scale-out limit orders at $0.483 (50%) and $0.506 (30%) and trail stop at $0.557 **will not execute pre-market**. They are correctly queued for 9:30 AM regular session.

**Verification at 9:30 AM:**
- Check if scale-outs fill as price moves
- Trail stop at $0.557 should adjust to 3% from intraday high
- Current high: $0.59 → 3% trail = $0.572 (close to existing $0.557)

### MRLN — Correct Pattern

MRLN has `overnight_tradable` — the stop at $8.72 (5% below $9.18 entry) with `extended_hours: false` is correct for regular session. Could also place with `extended_hours: true` for pre-market protection.

### Integration with Existing Workflow

The `alpaca-premarket-trading` skill's "Sequential (Only Reliable Method)" should be updated to include **asset attribute check before stop placement**:

```
Before placing stop at 9:30 AM ET:
1. Check asset attributes: `GET /v2/assets/{symbol}`
2. If `overnight_halted` in attributes → place stop with `extended_hours: false`
3. If `overnight_tradable` in attributes → can use `extended_hours: true` for pre-market protection
4. If both absent → default to `extended_hours: false`
```

### API Call for Asset Check
```bash
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/assets/RMSG" \
  | python -c "import json,sys; d=json.load(sys.stdin); print(d.get('attributes'))"
```

Returns: `["overnight_halted"]` or `["overnight_tradable", "has_options"]` etc.