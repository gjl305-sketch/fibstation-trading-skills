# Post-Open Monitor Session — 2026-06-09

**Date:** Tuesday, June 9, 2026 (10:31 UTC / 06:31 AM ET)
**Cron Job:** `trading-bot-monitor` (agent-driven, every 3 min during 9-16 ET)
**Session Type:** Agent-driven position monitoring + hard stop enforcement

---

## Market Context
- **Market Status:** Pre-market (opens 9:30 AM ET in ~3 hours)
- **Account Equity:** $107,693.38
- **Buying Power:** $318,769.91
- **Daily P&L:** -$38.97 (-0.04%) — within 3% limit
- **Peak Equity:** $108,555.22 (drawdown -0.42%)
- **Existing Equity Positions:** INHD (139), OCC (303), BYAH (2000) — TDIC closed

---

## Circuit Breakers
| Breaker | Status | Details |
|---------|--------|---------|
| **Penny Stock** | 🔴 **ACTIVE** | 3 losses: RMSG (-29%), BGMS (-18%), TDIC (-9.7%) — CARRIES OVER across sessions |
| **3-Loss (2hr)** | 🟢 Clear | Only 1 equity loss today (TDIC) |
| **Daily Loss 3%** | 🟢 Clear | -0.42% from peak |

**→ NO new sub-$5 entries permitted for remainder of session**

---

## Actions Taken

### 1. BYAH Hard Stop Execution
**Position:** 2,000 shares @ $1.55 avg entry
**Current:** $1.43 bid / no ask (spread 0%)
**P&L:** -6.5% (violated -5% hard stop)

**Workflow Executed:**
1. Cancelled 3 stale orders on BYAH:
   - 2 limit sells (1000@$1.67, 600@$1.75)
   - 1 stop order (400@$1.47)
2. Placed limit sell 2,000 @ $1.43 (current bid) with `extended_hours=true`
3. **FILLED @ $1.45 avg** (positive slippage vs $1.43 limit)

**Key Lesson:** In pre-market, hard stops require limit orders at bid with `extended_hours=true`. Market/stop orders rejected.

### 2. OCC Scale-Out Armed
**Position:** 303 shares @ $17.78 avg entry
**Current:** $18.78 (+5.62%)
**Orders Active:**
- 152 shares limit sell @ $18.67 (+5% from entry)
- 91 shares limit sell @ $19.56 (+10% from entry)
- 60 shares stop @ $16.89 (-5% from entry)

**Status:** First scale-out (50%) queued for 9:30 AM ET fill. Monitor for fill and place trailing stop on remaining 20%.

### 3. INHD Time-Stop Watch
**Position:** 139 shares @ $38.78 avg entry
**Current:** $38.63 (-0.39%)
**Orders Active:**
- 70 shares limit sell @ $40.73 (+5%)
- 42 shares limit sell @ $42.67 (+10%)
- 27 shares stop @ $36.84 (-5%)

**Status:** Near flat, entered 08:39 UTC. If no directional move by 09:45 ET → time-stop exit.

### 4. TDIC Closed Yesterday
**Realized Loss:** -9.7% (entry ~$0.57, exits at $0.515)
**Note:** Counts toward penny circuit breaker (3rd strike)

---

## MACD Filter Status
| Symbol | Data Source | MACD Computable? |
|--------|-------------|------------------|
| Small caps (SUNE, SMTK, TDIC, BYAH, NPT, MTEN) | Alpaca IEX | ❌ NO BARS |
| Mid caps (INHD, OCC) | Alpaca IEX | ❌ NO BARS |
| Large caps (QQQ, SPY, NVDA, AAPL) | Alpaca IEX | ✅ Available |

**Constraint:** Alpaca IEX feed lacks historical daily bars for small/mid caps — MACD filter **disabled** for non-large caps. TRADIER_TOKEN invalid (placeholder `VMCiAA...1V`).

---

## Order Management Fixes Applied
- **Partitioned stops after scale-outs:** Confirmed workflow from 09:26 AM ET (cancel full stop → replace with 20% qty) was correctly applied to OCC, INHD, BYAH, TDIC
- **BYAH stale order cleanup:** Old bracket/stop_limit orders from prior runs cancelled before new limit sell placed
- **No new entries:** Penny breaker correctly blocked MTEN buy limit at $2.80 (sub-$5)

---

## Key Lessons Reinforced

1. **Penny circuit breaker PERSISTS across sessions** — Not reset daily. 3 losses yesterday → no pennies today. Working correctly.

2. **Pre-market hard stops = limit at bid + extended_hours=true** — Market/stop orders rejected in extended hours. Limit at bid fills (BYAH filled $1.45 vs $1.43 limit).

3. **MACD filter gap for small caps requires Tradier fix** — Without valid TRADIER_TOKEN, 0/6 pre-market candidates had computable MACD on Alpaca IEX.

4. **OCC scale-out at +5% working** — 152 share limit @ $18.67 armed for 9:30 AM open. First scale-out of the day.

5. **Crypto positions stable** — DOGE +2.15% (nearing +5% scale-out at $0.0882). Others minor losses.

---

## Next Actions (at 09:30 ET Market Open)

1. **Watch OCC scale-out fill** (152 sh @ $18.67) — if filled, trail remaining 20% (60 sh) at 3% from high
2. **Monitor INHD** — if no move by 09:45 ET, exit flat (time stop)
3. **Re-evaluate large caps** (QQQ, NVDA, AMD, TSLA) — MACD computable, check for momentum entries
4. **Crypto monitor** — DOGE nearing +5% scale-out ($0.0882)
5. **Sell-off detector** (1-min cron) — active; alerts on -5%, -3% accelerating, breakeven giveback

---

## Files Referenced
- `scripts/daily_report.py` — Report generator (enhance with post-open section)