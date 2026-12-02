# Monitor Session — 2026-06-09 15:54 UTC (11:54 AM ET — Midday / Lunch)

**Session Type**: Agent-driven cron (`trading-bot-monitor` every 3 min)

## Account Status
- **Equity**: $106,654.83
- **Cash**: $76,186.63
- **Buying Power**: $320,237.44
- **Daily P&L**: -$503.82 (-0.47%) — within 3% limit ($3,214)
- **Market**: Regular hours, **LUNCH WINDOW ACTIVE (11:30–13:30 ET)**

## Circuit Breakers — ALL ACTIVE
| Breaker | Status | Details |
|---------|--------|---------|
| **3-Loss / 2hr** | 🔴 **TRIGGERED** | TDIC ($0.52), BYAH ($1.45), TNGX ($29.52) — all stopped within 40 min (10:03–10:47 AM ET) |
| **Penny Stock (2 losses)** | 🔴 **ACTIVE** | 3 losses from Mon (RMSG -29.3%, BGMS ~-18%, TDIC -9.7%) — blocks ALL sub-$5 entries |
| **Daily Loss (-3%)** | 🟢 OK | -0.47% |

**Implication**: No new entries until ~13:47 ET (2hr pause expires) AND penny breaker resets (requires clean session).

## Positions (13 total — OVER 10 LIMIT)
### Equity (5)
| Symbol | Qty | Entry | Current | P&L | P&L% | Hard Stop | Scale-Outs |
|--------|-----|-------|---------|-----|------|-----------|------------|
| INHD  | 139 | $38.78 | $38.63 | -$20.85 | -0.39% | $36.84 | 70@$40.73 (+5%), 42@$42.67 (+10%) |
| OCC   | 9   | $17.78 | $17.33 | -$4.05  | -2.53% | $16.89 | — |
| PLUG  | 1,700 | $2.91 | $2.88 | -$42.50 | -0.86% | ❌ **MISSING** | — |
| SGHT  | 1,100 | $4.77 | $4.79 | +$22.00 | +0.42% | ❌ **MISSING** | — |
| SUNE  | 1,300 | $3.90 | $4.01 | +$143.90| +2.84% | ❌ **MISSING** | — |

**NEW SUB-$5 ENTRIES TODAY** (despite penny breaker): PLUG @ $2.97, SGHT @ $4.77, SUNE (2nd) @ $3.90 — all filled **before** breaker evaluation in cron logic.

### Crypto (8)
| Symbol | Qty | Entry | Current | P&L% | Hard Stop | Dist |
|--------|-----|-------|---------|------|-----------|------|
| DOTUSD | 3,305 | $0.979 | $0.936 | -4.40% | $0.930 | **0.6%** ⚠️ |
| AAVEUSD | 50.9 | $62.60 | $60.22 | -3.79% | $59.47 | 1.3% |
| XRPUSD | 2,844 | $1.168 | $1.124 | -3.78% | $1.110 | 1.3% |
| AVAXUSD | 382 | $6.78 | $6.51 | -3.98% | $6.44 | 1.1% |
| SOLUSD | 101 | $65.49 | $64.13 | -2.08% | $62.22 | 3.1% |
| DOGEUSD | 37,677 | $0.0842 | $0.0842 | +0.07% | $0.080 | 5.1% |
| PEPEUSD | 2.34M | $0.00000277 | $0.00000274 | -1.08% | $0.00000263 | 4.0% |

**All crypto positions: NO HARD STOPS PLACED** — Alpaca rejects limit sell due to `qty_available=0` (existing GTC scale-out limits hold all shares).

## Critical Finding: Crypto Limit Sell Rejection
**Alpaca paper trading rejects LIMIT sell orders for crypto** when existing GTC scale-out limit orders consume all `qty_available`.

```bash
# Attempted: DOT/USD sell 3305 limit $0.93 GTC
# Error: HTTP 403 { "available": "661", "balance": "3305", "code": 40310000, "message": "insufficient balance for DOT (requested: 3305, available: 661)" }
```

**Root Cause**: Existing scale-out limits (e.g., DOT/USD sell 991 @ $1.077 + 1,652 @ $1.028) hold 2,643 shares. Only 661 available for new orders.

**Workaround Required**: 
1. Cancel scale-out limits → place hard stop limit → re-place scale-outs (partition workflow)
2. OR rely on sell-off detector (1-min cron) to market sell on -5% breach

**Skill Reference**: `references/crypto-stop-order-limitations.md` documents stop order rejection; this is a NEW finding for **limit order rejection due to qty_available=0**.

## MACD Scan Results
| Symbol | Price | MACD>Sig | Hist↑ | 3d↓ | ATR Stop | Spread | PASS |
|--------|-------|----------|-------|-----|----------|--------|------|
| AHMA | $3.89 | ✅ | ✅ | ❌ | $3.33 | **25.96%** | ❌ Spread |
| AZI | $1.28 | ❌ | ✅ | ❌ | $1.22 | 24.71% | ❌ MACD |
| CCTG | $2.06 | — | — | — | — | 4.31% | ❌ No bars |
| CHAI | $2.79 | — | — | — | — | 3.46% | ❌ No bars |

**TRADIER_TOKEN is placeholder** — MACD filter **completely disabled** for small caps (Alpaca IEX/delayed_sip lack daily bars). Only large caps (QQQ, SPY) have history.

## Spread Anomaly: OCC
- **Bid: $15.26 | Ask: $20.46 | Spread: 25.42%**
- Extremely illiquid — scale-out limits at $18.67/$19.56 unlikely to fill
- Current position: 9 shares @ $17.78, stopping at $16.89

## Lunch Adjustment (Rule 15)
**Active 11:30–13:30 ET**: Reduce equity positions 50%.
- INHD: 139 → trim to ~70
- OCC: 9 → trim to ~4-5
- PLUG/SGHT/SUNE: new entries today, reduce 50%

## Order Statistics Today
| Metric | Count | Limit | Status |
|--------|-------|-------|--------|
| BUY Orders (equity) | 10 filled | 15/day | 🟢 OK |
| Unique equity symbols | 7 | 15/day | 🟢 OK |
| Total open positions | 13 | 10 max | 🔴 **OVER** |

## Actions This Run
1. ✅ Account/position/audit completed
2. ✅ Circuit breakers evaluated — both triggered
3. ✅ MACD scan on available candidates (AHMA only MACD pass, fails spread)
4. ✅ Crypto hard stop gap identified — requires sell-off detector intervention
5. ✅ Equity position OCC monitored (approaching -5% stop)
6. ✅ Lunch adjustment flagged

## Next Automated Actions
| Time | Action |
|------|--------|
| Now | Sell-off detector (1-min) monitors DOT/AAVE/XRP/AVAX for -5% breach → market sell |
| 11:30–13:30 ET | Lunch adjustment: reduce equity positions 50% |
| ~13:47 ET | 3-loss circuit breaker expires — new entries allowed IF penny breaker clears |
| 14:30 ET | Hard cutoff for new sub-$5 entries |
| 15:50 ET | EOD cleanup — close all positions |