# Sunday Post-Market Scan — 2026-06-08 17:30 UTC

## Scan Context
- **When:** Sunday post-market (not a normal trading day)
- **Data source:** Friday 6/8 close
- **Expiry:** Monday 6/9 (1 DTE)
- **Cron time:** 21:00 ET Sunday

## Market Condition (Friday Close)
- **QQQ:** +2.07% ($719.98 from $705.38)
- **SPY:** +0.65% ($742.26 from $737.45)
- **Thesis:** Bullish Friday session — bounce continuation

## Options Flow
- Heavy CALL buying on **1 DTE Monday expiry**
- No 0DTE available (Saturday expiry would have been Friday)
- Zero qualifying PUTs in filter

## Key Findings

### Greeks/IV Available for 1 DTE
Unlike previous sessions where 0-1 DTE lacked Greeks on indicative feed, **this session's chain included full Greeks (delta, gamma, theta, vega, rho) and IV for all 1 DTE contracts.**

### IV Environment
- **SPY IV extremely low (16-18%)** — near cycle lows, cheap gamma for directional longs
- **QQQ IV moderate (26-28%)** — higher premium but stronger momentum (+2% vs SPY +0.65%)

### Volume/OI Ratios
- **SPY up to 11×** (55k vol vs 5k prev)
- **QQQ up to 3.6×**

### All Setups Were CALLs
Zero qualifying PUTs in the filter.

## Filtering Applied
- DTE 0-14 (found 1 DTE only)
- Delta 0.3-0.5
- Volume > 100
- Vol/OI ratio > 0.5
- IV < 25% → Directional Long, IV > 30% → Credit Spread, else Neutral

## Top 3 Setups Generated

| # | Contract | DTE | Type | Strike | Mid | Delta | IV | Vol Surge | Setup |
|---|----------|-----|------|--------|-----|-------|-----|-----------|-------|
| 1 | SPY 743C Jun 9 | 1 | Call | $743 | $2.04 | 0.42 | 17.2% | 11× | **Directional Long** — Cheap gamma, massive volume |
| 2 | QQQ 721C Jun 9 | 1 | Call | $721 | $3.55 | 0.46 | 27.3% | 3.6× | **Neutral IV** — Stronger underlying momentum |
| 3 | SPY 742C Jun 9 | 1 | Call | $742 | $2.59 | 0.48 | 17.9% | 7.7× | **Directional Long** — Slightly ITM, huge volume |

## Weekly Follow-Ups (4-8 DTE)
- **QQQ 722C Jun 12 (4 DTE):** IV 27%, delta 0.45, vol surge 1.7×
- **SPY 744C Jun 16 (8 DTE):** IV 15%, delta 0.46, vol surge 1.7×

## Voice Delivery
`cron-voice-deliver.py` executed successfully, returned MP3 path for Telegram.

## Silent Mode
Not triggered — 3 actionable setups found.

## Comparison with Previous Sessions

| Aspect | Friday Post-Market | Monday Pre-Market | Mid-Day Market Hours | **Sunday Post-Market** |
|--------|-------------------|-------------------|---------------------|-------------------|
| Data freshness | Same-day (0DTE) | 1-day stale | Live | 2-day stale (Fri→Sun) |
| Primary expiry | Next weekly (Fri) | Current weekly | 0-4 DTE | Next weekly (Mon) |
| Flow direction | CALL surges | PUT surges | Mixed (CALL dominant) | **CALL surges** |
| Market regime | Gap down → reversion | Gap down → continuation | Pullback → reversion | **Bullish Fri → continuation** |
| Greeks availability | 0DTE: ❌, 1DTE: ❌ | 0DTE: N/A, 1DTE: ❌ | 0-1DTE: ❌, 2+DTE: ✅ | **1DTE: ✅** |

**Notable:** This is the **first session where 1 DTE contracts had full Greeks/IV** on indicative feed. Previous sessions showed Greeks only for 2+ DTE. This may indicate feed variability or symbol-specific availability.