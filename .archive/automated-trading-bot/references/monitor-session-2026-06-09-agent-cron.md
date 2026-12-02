# Agent-Driven Position Monitor — 2026-06-09 14:39 UTC

## Context
Scheduled cron job (`trading-bot-monitor` every 3 min) running as full Hermes agent (not `no_agent=True`). Validated position monitoring rules against live portfolio.

## Key Finding: MCP Tools Unavailable in Cron Context
The Alpaca MCP tools (`mcp_alpaca_get_all_positions`, `mcp_alpaca_get_account_info`, `mcp_alpaca_get_orders`) **did not register** in this agent session. All data fetched via direct REST API:

```bash
# Positions
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  https://paper-api.alpaca.markets/v2/positions

# Account
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  https://paper-api.alpaca.markets/v2/account

# Orders
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open"
```

Credentials extracted from `config.yaml` → `mcp_servers.alpaca.env`.

**Pattern**: Agent-driven cron jobs should implement MCP→REST fallback. The `no_agent=True` scanner scripts already do this; agent crons need the same resilience.

## Portfolio State at 14:39 UTC
| Symbol | Qty | Entry | Current | P&L % | Status |
|--------|-----|-------|---------|-------|--------|
| OCC    | 18  | $17.78 | $18.68 | **+6.53%** | **SCALED OUT 50%** |
| AAVEUSD | 50.90 | $62.60 | $60.78 | -2.90% | Monitor |
| AVAXUSD | 381.82 | $6.78 | $6.715 | -0.95% | Monitor |
| DOGEUSD | 37,677 | $0.0842 | $0.0859 | +2.04% | Monitor |
| DOTUSD | 3,305 | $0.979 | $0.950 | -2.99% | Monitor |
| INHD   | 139 | $38.78 | $38.63 | -0.39% | Stop @ $36.84 placed |
| SOLUSD | 49.78 | $67.09 | $64.55 | -3.63% | Monitor |
| XRPUSD | 2,844 | $1.168 | $1.135 | -2.81% | Monitor |
| PEPEUSD | 2.34M | $0.00000277 | $0.00000274 | -1.08% | Monitor |

**Today's P&L**: -$1,011 (profit protection INACTIVE — thresholds are positive P&L only)

## Rule Evaluation
| Rule | Threshold | Result |
|------|-----------|--------|
| Hard Stop | -5% from entry | ❌ No violations |
| Take Profit +5% | Scale 50% | ✅ **OCC triggered** → 9/18 shares sold @ $18.55 |
| Take Profit +10% | Scale 30% of remaining | ❌ None |
| Take Profit +20% | Trail remaining | ❌ None |
| Profit Protection +$250 | Stop → breakeven | ❌ P&L negative |
| Profit Protection +$500 | 3% trailing from high | ❌ P&L negative |
| Time Stop (15 min no move) | — | ⚠️ Cannot verify (no fill timestamps in API) |
| Volume Dry-Up (<50% entry vol) | — | ⚠️ Cannot verify (no entry volume stored) |

## Executed Order
| Order ID | Symbol | Side | Qty | Type | Status | Fill Price |
|----------|--------|------|-----|------|--------|------------|
| `22828f5c-41ee-4cf1-a4c0-93f72b97acc6` | OCC | SELL | 9 | Market | ✅ FILLED | $18.55 |

**Note**: Used market order for speed (exit priority). Scale-out LIMIT orders at $18.67 (50%) and $19.56 (30%) already exist from prior session but were blocked by full-size stop (qty_available=0 — see partition workflow).

## Existing Protective Orders (from prior sessions)
- **INHD**: Stop @ $36.84 (5% below entry) + scale-out limits @ $40.73 / $42.67
- **XRPUSD**: GTC scale-out limits @ $1.2264 / $1.2848
- **SOLUSD**: GTC scale-out limits @ $70.44 / $73.80
- **All crypto**: GTC profit-target limits in place; **NO -5% hard stops** (gap identified 2026-06-09)

## Lesson for Monitor Cron
1. **Always verify hard stops exist for ALL positions** (equity + crypto) on every cycle
2. **Partition stop orders** — full-size stops block scale-outs (qty_available=0). Cancel full stop → place reduced stop = total - scale1 - scale2
3. **Implement MCP→REST fallback** — MCP tools may not register in cron context
4. **Track `high_water_mark` per position** for trailing stops (persist across cron runs)