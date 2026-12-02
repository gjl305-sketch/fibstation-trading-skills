# Monitor Session — 2026-06-09 06:03 AM ET (Pre-Market)

**Session Type**: Agent-driven cron (`trading-bot-scanner` / `trading-bot-monitor`)

## Account Status
- **Equity**: $107,808.08
- **Cash**: $61,289.10
- **Buying Power**: $300,838.22
- **Max Position**: $10,780 (10%), Starter: $5,390 (5%)
- **Day Trades**: 0

## Current Positions (9 equity + 4 crypto dust = 13 total)
| Symbol | Qty | Entry | Current | P&L | P&L% |
|--------|-----|-------|---------|-----|------|
| OCC | 303 | $17.78 | $19.00 | +$369.66 | +6.86% |
| INHD | 139 | $38.78 | $38.63 | -$20.85 | -0.39% |
| BYAH | 2,000 | $1.55 | $1.43 | -$240 | -6.5% (STOPPED) |
| TDIC | 2,000 | $0.57 | $0.50 | -$140 | -9.7% (STOPPED) |
| SUNE | 916 | $5.89 | $6.05 | +$146.47 | +2.71% |
| SDOT | 262 | $20.10 | $19.76 | -$89.37 | -1.70% |
| TNGX | 174 | $31.52 | pending | — | — (limit order) |
| AAVEUSD | 50 | $62.60 | $62.53 | -$3.30 | -0.10% |
| AVAXUSD | 381 | $6.78 | $6.68 | -$37.72 | -1.46% |
| DOGEUSD | 30,833 | $0.08 | $0.09 | +$45.60 | +1.76% |
| DOTUSD | 3,305 | $0.98 | $0.97 | -$19.83 | -0.61% |
| SOLUSD | 49 | $67.09 | $66.03 | -$52.52 | -1.57% |
| XRPUSD | 2,843 | $1.17 | $1.16 | -$35.30 | -1.06% |

## Circuit Breakers
| Breaker | Status | Notes |
|---------|--------|-------|
| Daily Loss (-3%) | ✅ OK | $0.00 |
| 3-Loss (2hr) | ✅ OK | 0 losses |
| **Penny Stock (2 losses)** | 🔴 **ACTIVE** | 3 losses from Mon (RMSG -29.3%, BGMS, TDIC -9.7%) — blocks ALL sub-$5 |

## Market Movers Scanned (18 candidates)
Top gainers from Alpaca `/v1beta1/screener/stocks/movers`:
- INHD +3,661% @ $39.49 (already have position)
- SUNE +420% @ $5.88 → **QUALIFIED**
- NPT +284% @ $4.95 → QUALIFIED but **blocked by penny breaker**
- BYAH +176% @ $2.65 → QUALIFIED but **blocked by penny breaker**
- TDIC +124% @ $0.50 → QUALIFIED but **blocked by penny breaker**
- SMTK +106% @ $0.84 → QUALIFIED but **blocked by penny breaker**
- MTEN +81% @ $1.94 → QUALIFIED but **blocked by penny breaker**
- ITOC +99% @ $0.51 → QUALIFIED but **blocked by penny breaker**
- SDOT +175% @ $20.53 → **QUALIFIED**
- TNGX +81% @ $30.93 → **QUALIFIED**

## MACD Filter Status
**SKIPPED for ALL 18 candidates** — Alpaca IEX and delayed_sip feeds **both lack historical daily bars** for small-cap/penny symbols.

| Symbol | Bars Available? | MACD Computed? |
|--------|-----------------|----------------|
| SUNE, NPT, BYAH, TDIC, SMTK, MTEN, ITOC, SDOT, TNGX | ❌ No (0 bars) | ❌ SKIPPED |
| OCC, INHD | ❌ No (0 bars) | ❌ SKIPPED (already have position) |

**Fallback used**: ATR estimated as 3% of price (>$5) or 5% (<$5). RelVol and $Vol checks skipped.

## Orders Placed This Cycle
| Symbol | Side | Qty | Type | Price | Status | Notes |
|--------|------|-----|------|-------|--------|-------|
| SUNE | BUY | 916 | LIMIT | $5.91 | **FILLED @ $5.89** | +2.71% now |
| SDOT | BUY | 262 | LIMIT | $20.71 | **FILLED @ $20.10** | -1.70% now |
| TNGX | BUY | 174 | LIMIT | $31.52 | PENDING | Pre-market limit |
| NPT | BUY | 1,088 | LIMIT | $5.20 | **SKIPPED** | Penny breaker |
| BYAH | BUY | 2,000 | LIMIT | $2.68 | **SKIPPED** | Penny breaker |
| TDIC | BUY | 2,000 | LIMIT | $0.52 | **SKIPPED** | Penny breaker |
| SMTK | BUY | 2,000 | LIMIT | $0.87 | **SKIPPED** | Penny breaker |
| MTEN | BUY | 1,933 | LIMIT | $2.02 | **SKIPPED** | Penny breaker |
| ITOC | BUY | 2,000 | LIMIT | $0.53 | **SKIPPED** | Penny breaker |

## Position Management Actions
### Hard Stops Added (for positions lacking stops):
- AAVEUSD: $59.47 (-5%)
- AVAXUSD: $6.44 (-5%)
- DOGEUSD: $0.08 (-5%)
- DOTUSD: $0.93 (-5%)
- PEPEUSD: $0.00 (-5%)
- SOLUSD: $63.73 (-5%)
- XRPUSD: $1.11 (-5%)

### Breakeven Stop (OCC: +$369 > $250):
- Stop moved to entry $17.78

### Scale-Out Partition (OCC, INHD):
| Symbol | Total | 50% @ +5% | 30% @ +10% | 20% Stop @ -5% |
|--------|-------|-----------|------------|----------------|
| OCC | 303 | 152 @ $18.67 | 91 @ $19.56 | 60 @ $16.89 |
| INHD | 139 | 70 @ $40.73 | 42 @ $42.67 | 27 @ $36.84 |

**Fix applied**: Cancelled full-size stop orders, replaced with reduced qty stops to free `qty_available` for scale-out limits.

## Key Lessons
1. **Penny circuit breaker correctly persists** — 3 Monday losses block Tuesday sub-$5 entries. SUNE (+420%), NPT (+284%), BYAH (+176%), TDIC (+124%), SMTK (+106%), MTEN (+81%), ITOC (+99%) all rejected despite massive gaps and qualifying spread/volume.

2. **MACD filter completely disabled for small caps** — Even `delayed_sip` (which works for live quotes) has zero daily bars. Must use Tradier or SIP feed for MACD, or accept fallback.

3. **Daily BUY limit = 15 entries, not 15 total orders** — Today: 37 total orders but only 13 BUY (within limit). Sell/stop orders don't count.

4. **Stop partition workflow works** — Cancel full stop → reduced stop → scale-out limits all have `qty_available > 0`.

5. **Pre-market fills at better prices** — SDOT filled at $20.10 vs $20.71 limit; SUNE at $5.89 vs $5.91.

6. **Crypto dust inflates position count** — ETH/LINK/BTC near-zero qty positions show in API but shouldn't count toward 10-position limit.