# Alpaca Options Chain Cron Scan — 2026-06-09 (15-min scheduled)

## Scan Summary
- **Timestamp**: 2026-06-09 (Monday, post-market ~20:22 ET)
- **Type**: Automated 15-min cron scan (equity options only)
- **Underlyings scanned**: QQQ, SPY (core) + market movers from `mcp_alpaca_get_market_movers`
- **DTE range**: 0-14 days
- **Pages fetched**: 3 pages per underlying (600 contracts each via pagination)

## Market Context
| Underlying | Price | Change vs Prior Close | Prior Close | Daily Volume | Notes |
|------------|-------|----------------------|-------------|--------------|-------|
| QQQ | $715.53 | +1.44% | $705.38 | 1,075,556 | Strong bullish momentum |
| SPY | $739.24 | +0.24% | $737.45 | 1,709,067 | Neutral/grind higher |

## Key Finding: IV/Greeks Missing from Chain Snapshot (Indicative Feed) — **Re-Validated**
**Critical**: 
- Page 1 (0 DTE expiries): **0 of 200 contracts** had IV/Greeks in chain snapshot
- Page 2 (1 DTE expiries): **120 of 200 QQQ**, **67 of 200 SPY** had IV/Greeks
- Page 3 (2-3 DTE expiries): **181 of 200 QQQ**, most SPY had IV/Greeks
- **Workaround**: `mcp_alpaca_get_option_snapshot` on specific symbols returned full Greeks + IV for all expiries
- **Lesson**: Cannot rely on chain snapshot for 0-2 DTE Greeks/IV on indicative feed. Always verify and fall back to snapshot tool. This was documented 2026-06-09 and re-confirmed.

## Top 3 Setups (Filtered: vol/OI > 0.5, vol > 100, spread < 50%, mid > $0.10, has Greeks+IV)

### 1. QQQ 732C Jun 11 (2 DTE) — Bullish Continuation
| Metric | Value |
|--------|-------|
| **Premium** | $1.26 / $1.32 | **Mid: $1.29** | Spread: 2.3% |
| **Greeks** | IV 30.0% | Delta 0.156 | Gamma 0.0151 | Theta -$0.97/day |
| **Flow** | Vol 7,825 | OI 281 | **Vol/OI 27.85×** | Vol Surge 7.0× |
| **Moneyness** | -2.3% OTM |
| **Catalyst** | Highest vol/OI in 2-3DTE call space; 7× volume surge; clean delta for directional acceleration; IV at 30% (not elevated) |
| **Plan** | Entry $1.25–$1.35 | Stop $0.65 (50% decay) | Target $1.60–$1.95 (25-50% gain) | Max hold 1 day |

### 2. SPY 744C Jun 10 (1 DTE) — Momentum Scalp
| Metric | Value |
|--------|-------|
| **Premium** | $1.75 / $1.79 | **Mid: $1.77** | Spread: 1.1% |
| **Greeks** | IV 23.6% | Delta 0.306 | Gamma 0.0384 | Theta -$1.62/day |
| **Flow** | Vol 12,993 | OI 1,877 | **Vol/OI 6.92×** | Vol Surge 5.5× |
| **Moneyness** | -0.6% OTM |
| **Catalyst** | Strong call momentum into weekly expiry; delta in sweet spot (0.30); **low IV (23.6%)** favors directional buy; tight 1.1% spread |
| **Plan** | Entry $1.70–$1.85 | Stop $0.90 (50% decay) | Target $2.30–$2.65 (30-50% gain) | Max hold same day |

### 3. QQQ 719C Jun 11 (2 DTE) — High-Conviction Directional
| Metric | Value |
|--------|-------|
| **Premium** | $5.60 / $5.66 | **Mid: $5.63** | **Spread: 0.5%** |
| **Greeks** | IV 34.0% | Delta 0.430 | Gamma 0.0218 | Theta -$1.81/day |
| **Flow** | Vol 2,585 | OI 328 | **Vol/OI 7.88×** | Vol Surge 1.1× |
| **Moneyness** | -0.5% OTM (near ATM) |
| **Catalyst** | Near-ATM with **0.5% spread** (exceptional liquidity); delta 0.43 = strong directional exposure; high OI confirms institutional interest |
| **Plan** | Entry $5.60–$5.70 | Stop $2.80 (50% decay) | Target $7.00–$7.90 (25-40% gain) | Max hold 1-2 days |

## Notable Market Structure Observations

### QQQ — Put/Call Timeframe Divergence
| Timeframe | Signal | Details |
|-----------|--------|---------|
| **1DTE (Jun 10)** | 🛑 Bearish hedging | Heavy PUT buying 680–710 strikes, vol/OI 6–13×, IV 40–58% |
| **2-3DTE (Jun 11-12)** | 🟢 Bullish continuation | Heavy CALL buying 730–736 strikes, vol/OI 9–28×, IV 28–30% |

### SPY — Extreme 1DTE Put Hedging
| Contract | Vol | OI | Vol/OI | IV | Delta | Signal |
|----------|-----|-----|--------|-----|-------|--------|
| SPY 720P Jun 10 | 133,724 | 1,339 | **99.87×** | 33.8% | -0.067 | 🛑🛑 Massive tail hedge |
| SPY 725P Jun 10 | 18,264 | 773 | 23.63× | 30.9% | -0.112 | 🛑 Downside protection |
| SPY 744C Jun 10 | 12,993 | 1,877 | 6.92× | 23.6% | 0.306 | 🟢 Weekly momentum |

**Divergence Alert**: QQQ shows put-call timeframe split (bearish 1DTE vs bullish 2-3DTE). SPY shows **extreme 1DTE put hedging (99× vol/OI at 720P)** — suggests smart money protecting against downside gap tomorrow. SPY 1DTE calls overwhelmed by put volume.

## Scoring Methodology (Validated This Session)
| Factor | Weight | Thresholds |
|--------|--------|------------|
| Vol/OI Ratio | 2 pts | >0.5 (high), >0.3 (mod) |
| IV Level | 2/1 pts | >35% (sell), 25-35% (elevated), <20% (buy) |
| Delta | 2/1 pts | 0.30-0.50 (good), 0.20-0.30/0.50-0.65 (OK) |
| DTE | 2/1 pts | 1-7 (good), 0 (scalp), 8-14 (weekly) |
| Volume Surge | 2/1 pts | >2.0x (surge), >1.0x (up) |
| Directional Alignment | 1 pt | Call + bullish underlying / Put + bearish |
| Spread | 1/0.5 pts | <10% (tight), <20% (OK) |
| Open Interest | 1/0.5 pts | >500 (good), >100 (OK) |
| **Min Score** | **4 pts** | — |

## Voice Delivery
- Generated via `cron-voice-deliver.py` → `C:\Users\germi\AppData\Local\Temp\hermes_voice_7kn62hoo.mp3`
- Summary: "Options scan complete. Top three setups: QQQ 732 call June 11, two days out, vol-OI ratio twenty-eight x, delta fifteen, IV thirty percent. SPY 744 call June 10, one day out, vol-OI seven x, delta thirty-one, IV twenty-four percent. QQQ 719 call June 11, delta forty-three, tight spread, high conviction."

## Pagination & API Usage Notes
- **QQQ**: 3 pages fetched (tokens: `UVFRMjYwNjA5QzAwNzQ5MDAw` → `UVFRMjYwNjEwUDAwNzQ0MDAw` → `UVFRMjYwNjEyQzAwNzM5MDAw`)
- **SPY**: 3 pages fetched (tokens: `U1BZMjYwNjA5QzAwNzM3MDAw` → `U1BZMjYwNjEwQzAwNzc1MDAw` → `U1BZMjYwNjExUDAwNzMyMDAw`)
- Total contracts analyzed: ~600 per underlying
- Snapshot tool batch calls: 9 contracts (first page missing IV/Greeks)

## Files Generated
- This reference: `references/alpaca-options-chain-cron-scan-2026-06-09.md` (updated with actual scan results)
- Scoring script: `scripts/score_setups.py` (reusable for future cron runs)