# Position Monitor Session — 2026-06-09 14:19 UTC

**Type:** Agent-driven cron run (position monitoring cycle)

## Account Snapshot
- Portfolio Value: $107,150.93
- Prior Close Equity: $107,732.35
- **Today's P&L: -$581.42** (negative → no profit protection rules triggered)

## Positions Evaluated (12 total)

| Symbol | Qty | Entry | Current | P&L % | Status |
|--------|-----|-------|---------|-------|--------|
| **TNGX** | 139 | $31.50 | $29.51 | **-6.32%** | 🔴 **HARD STOP BREACHED** |
| OCC | 60 | $17.78 | $19.75 | +11.1% | 🟡 Scale-out missing |
| SOLUSD | 49.78 | $67.09 | $65.50 | -2.37% | OK |
| DOTUSD | 3,305 | $0.979 | $0.957 | -2.20% | OK |
| XRPUSD | 2,844 | $1.168 | $1.150 | -1.55% | OK |
| AAVEUSD | 50.90 | $62.60 | $62.00 | -0.95% | OK |
| AVAXUSD | 381.8 | $6.78 | $6.72 | -0.95% | OK |
| DOGEUSD | 30,834 | $0.084 | $0.0859 | +2.26% | OK |
| PEPEUSD | 2.34M | $0.00000277 | $0.0000028 | +1.08% | OK |
| INHD | 139 | $38.78 | $38.63 | -0.39% | Protected (stop @ $36.84) |
| ETHUSD | ~0 | $1,564.60 | $1,646.27 | +16.7% | Dust |
| LINKUSD | ~0 | $7.50 | $7.80 | +5.3% | Dust |

## Actions Executed

### TNGX — Emergency Hard Stop Exit
- **Rule:** HARD STOP at -5% from entry ($31.50 × 0.95 = $29.925)
- **Market Price:** $29.51 (-6.32%)
- **No stop order existed** on position
- **Action:** MARKET SELL 139 shares
- **Order ID:** `d8914aa5-02eb-4465-b213-35b2edbff1eb`
- **Result:** ✅ FILLED — position removed, order no longer in open orders

## Issues Requiring Follow-Up

### 1. OCC — Take-Profit Scale-Out Blocked by Full-Size Stop
- **Position:** 60 shares @ $17.78 entry, currently $19.75 (+11.1%)
- **Expected Scale-Out:** 50% @ +5% (+30 sh), 30% of remainder @ +10% (+9 sh)
- **Blocker:** Stop-limit order for **all 60 shares at $17.78 (breakeven)** holds `qty_available=0`
- **Existing Orders:** 
  - Stop-limit: 60 @ $17.78 stop/$17.78 limit (ID: `3f563bfc-851b-43ff-ba8b-04f066597ecd`)
  - Limit: 42 @ $42.67, 70 @ $40.73 (sell scale-outs — but blocked by qty_available=0)
- **Fix Required:** Cancel full-size stop, replace with reduced stop for remaining 21 shares (after scale-outs), then place scale-out limits. Same partition workflow documented for pre-market (INHD/BYAH/TDIC) must run on **every monitor cycle**.

### 2. Time-Stop / Volume Dry-Up Rules Not Evaluatable
- **Fill timestamps** not available via MCP `get_all_positions` — cannot check 15-min no-movement rule
- **Volume at entry** not available — cannot check 50% volume dry-up rule
- **Workaround:** Either (a) maintain local position state file with fill_time/entry_volume, or (b) query Alpaca `/v2/account/activities/FILL` for fill history per symbol

### 3. Portfolio P&L Negative → No Profit Protection Applied
- Today's P&L: -$581.42
- All portfolio-level profit protection rules (breakeven stops at +$1,000, trailing at +$500, etc.) correctly **not triggered**

## MCP Tool Notes
- `mcp_alpaca_get_all_positions`: Returns `unrealized_plpc`, `avg_entry_price`, `current_price` — sufficient for P&L% stops
- `mcp_alpaca_get_account_info`: Returns `equity` and `last_equity` — used for today's P&L
- `mcp_alpaca_get_orders`: Shows all open orders including stops/limits blocking qty_available
- **Missing from MCP:** Fill time, fill volume, high-water-mark per position

## Recommendations for Monitor Cron
1. **On every cycle:** Check each position for stop/scale-out partition — if full-size stop exists + scale-out limits queued but blocked (`qty_available=0`), auto-cancel/replace with partitioned stop
2. **Add local state file** for `high_water_mark`, `fill_time`, `entry_volume` per position (persist across cron runs)
3. **Query fill history** via `mcp_alpaca_get_account_activities_by_type(type="FILL")` for missing time/volume data