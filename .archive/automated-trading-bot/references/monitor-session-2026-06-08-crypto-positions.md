# Crypto Position Monitor — 2026-06-08 (Agent-Driven Cron)

**Session Type:** Agent-driven position monitoring cron for crypto positions  
**Market State:** 24/7 crypto (session ran ~19:05 UTC / 3:05 PM ET)  
**Account:** PA3KYCQ9AO80 (Paper, $108,046 equity)

---

## Positions at Monitoring Time

| Symbol | Qty | Entry | Current | P&L % | Qty Available | Status |
|--------|-----|-------|---------|-------|---------------|--------|
| AAVEUSD | 50.90 | $62.60 | $63.99 | +2.22% | 10.18 | Hold |
| **ADAUSD** | 971.64 | $0.1619 | $0.1714 | **+5.88%** | **0.00** | **SCALE-OUT BLOCKED** |
| AVAXUSD | 381.82 | $6.78 | $6.86 | +1.22% | 76.36 | Hold |
| DOGEUSD | 30,833.68 | $0.084 | $0.0868 | +3.29% | 6,166.74 | Hold |
| DOTUSD | 3,305.03 | $0.979 | $0.985 | +0.60% | 661.00 | Hold |
| ETHUSD | 2.7e-8 | $1,564.60 | $1,682.40 | +7.14% | 2.7e-8 | Dust |
| LINKUSD | 0.00042 | $7.50 | $8.04 | +7.14% | 0.00042 | Dust |
| PEPEUSD | 2.34M | $0.00000277 | $0.00000285 | +2.89% | 467,831 | Hold |

---

## Rule Evaluation Results

| Rule | Triggered | Action Required |
|------|-----------|-----------------|
| HARD STOP (-5%) | ❌ No | — |
| TAKE PROFIT 5% (sell 50%) | ⚠️ **ADAUSD** | **SELL 485.82 ADA** |
| TAKE PROFIT 10% (sell 30%) | ❌ No | — |
| TAKE PROFIT 20% (sell rest) | ❌ No | — |
| PROFIT PROTECTION ($500+) | ❌ P&L = -$5.13 | — |
| TIME STOP (15 min flat) | ❓ Unknown | No entry timestamps in position data |
| VOLUME DRY-UP (<50% entry vol) | ❓ Unknown | No volume-at-entry data |

---

## Execution Attempted

### ADAUSD 50% Scale-Out (485.82 units)

| Attempt | Tool | Result |
|---------|------|--------|
| 1 | `mcp_alpaca_place_crypto_order` | **REJECTED 403** — `insufficient balance for ADA (requested: 485.82, available: 0)` |
| 2 | `mcp_alpaca_close_position` (symbol: ADAUSD) | **FAILED 404** — `symbol not found: {symbol_or_asset_id}` |
| 3 | `mcp_alpaca_close_position` (symbol: ADA/USD) | **FAILED 404** — `symbol not found: {symbol_or_asset_id}` |
| 4 | `mcp_alpaca_close_position` (symbol: ADA) | **FAILED 404** — `symbol not found: {symbol_or_asset_id}` |
| 5 | `mcp_alpaca_close_position` (asset_id: 1148433b-...) | **MCP SERVER UNREACHABLE** — 3 consecutive failures |

**Root Cause:** `qty_available` shows 0 for ADAUSD despite `qty: 971.64`. Likely settlement hold from heavy selling today (10k+ ADA sold in last ~6 hours per activity log).

---

## Blockers Discovered

| Blocker | Impact | Workaround |
|---------|--------|------------|
| `qty_available = 0` for ADAUSD | Mandatory +5% scale-out cannot execute | Wait for settlement; re-check `qty_available > 0` before retry |
| `mcp_alpaca_close_position` fails for crypto symbols | Cannot close positions via MCP tool | Use Alpaca REST API directly: `DELETE /v2/positions/{symbol_or_asset_id}` |
| MCP server unreachable after failures | No further MCP calls possible | Wait ~20-46s auto-retry; fallback to direct REST API |
| No position entry timestamps in `mcp_alpaca_get_all_positions` | Cannot enforce 15-min time-stop rule | Need external tracking of entry times |
| No volume-at-entry data | Cannot enforce volume dry-up rule | Need external tracking of entry volumes |

---

## Recommendations for Automated Trading Bot

### 1. Add `qty_available` Check to Monitor Logic
Before attempting scale-out/stop orders:
```python
if position['qty_available'] < required_qty:
    alert(f"{symbol}: qty_available ({qty_available}) < required ({required_qty}) — settlement hold likely")
    schedule_retry(minutes=5)
```

### 2. Use Alpaca REST API for Crypto Position Closure
`mcp_alpaca_close_position` doesn't work for crypto symbols. Use direct REST:
```bash
curl -X DELETE "https://paper-api.alpaca.markets/v2/positions/ADA/USD" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET"
```
Note: Crypto symbol format for REST API is `ADA/USD` (with slash), not `ADAUSD`.

### 3. Track Entry Metadata Externally
Position monitoring rules (time stop, volume dry-up) require data not in Alpaca position response. Store on entry:
- `entry_timestamp` → for 15-min time stop
- `entry_volume` (from quote/bar at entry) → for volume dry-up
- `high_water_mark` → for trailing stops

### 4. MCP Server Failure Handling
When MCP tools fail repeatedly:
- Switch to direct REST API calls (curl/urllib)
- Both use same credentials from config.yaml
- REST API is more reliable for order operations

---

## Today's P&L Context

| Metric | Value |
|--------|-------|
| Portfolio Value | $108,045.91 |
| Previous Close | $108,051.04 |
| **Today's Realized P&L** | **-$5.13** |
| Crypto Unrealized P&L | +$217.53 |
| Profit Protection Triggers | None (negative realized P&L) |

---

## Cron Job Metadata

- **Job Name:** Position monitor (not a named cron — run as agent-driven task)
- **Trigger:** Scheduled position check
- **Duration:** ~2 minutes before MCP failure
- **Output:** This report (delivered automatically)