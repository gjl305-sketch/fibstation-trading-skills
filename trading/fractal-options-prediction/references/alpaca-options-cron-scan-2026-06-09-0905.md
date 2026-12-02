# Alpaca Options Cron Scan — 2026-06-09 09:05 ET

**Schedule**: 15-min cron job (Mon-Fri market hours)

**Underlying Context:**
- QQQ: 722.75 (+0.93% vs 716.05 prev close)
- SPY: 743.70 (+0.60% vs 739.24 prev close)
- **Rotational divergence confirmed**: QQQ bullish 2-3DTE call flow | SPY bearish 1DTE put hedging

**Chain Data Retrieved:**
- QQQ: 2 pages × 200 contracts = 400 contracts scanned (DTE 0-14, strikes 700-750)
- SPY: 2 pages × 200 contracts = 400 contracts scanned (DTE 0-14, strikes 720-770)
- QQQ qualifying (with IV & Greeks): 96 (page 1) + 199 (page 2) = 295
- SPY qualifying (with IV & Greeks): 93 (page 1) + 197 (page 2) = 290

**Greeks/IV Availability (validated):**
- 1DTE (Jun 10): QQQ has Greeks/IV in chain ✅ | SPY has Greeks/IV in chain ✅
- 2-3DTE (Jun 11-12): Both have Greeks/IV in chain ✅
- 0DTE (Jun 9): Not in scan range (expired)

**Top 3 Actionable Setups:**

### 1. QQQ 730C 3DTE (Jun 12) — Bullish directional call
| Metric | Value |
|--------|-------|
| IV | 26.3% |
| Delta | 0.34 |
| Theta | -1.09 |
| Spread | 0.5% |
| Vol | 19,426 |
| OI | 27,784 |
| Vol/OI | 0.70 |
| Mid | $3.89 |
| **Score** | ~62 (high conviction) |

**Catalyst**: QQQ +0.93% momentum, 3DTE theta manageable, tightest spread in chain
**Entry**: $3.85-3.95 | **Stop**: -50% premium | **Target**: +50% premium or DTE-10 exit

### 2. SPY 742P 1DTE (Jun 10) — Bearish hedge / mean reversion put
| Metric | Value |
|--------|-------|
| IV | 20.4% |
| Delta | 0.37 |
| Theta | -1.46 |
| Spread | 0.4% |
| Vol | 11,265 |
| OI | 1,732 |
| **Vol/OI** | **6.50** (massive new put buying) |
| Mid | $2.00 |

**Catalyst**: Extreme vol/OI = fresh put hedging at 742 strike, SPY at session high 743.7
**Entry**: $1.95-2.05 | **Stop**: -50% premium | **Target**: +50% premium or EOD exit

### 3. QQQ 715P 1DTE (Jun 10) — High IV premium put
| Metric | Value |
|--------|-------|
| IV | 34.4% |
| Delta | 0.28 |
| Theta | -2.16 |
| Spread | 1.3% |
| Vol | 8,604 |
| OI | 4,915 |
| Vol/OI | 1.75 |
| Mid | $2.29 |

**Catalyst**: Elevated IV (34%) = rich premium, vol surge confirms interest, 7.5% OTM
**Entry**: $2.25-2.35 | **Stop**: -50% premium | **Target**: +50% premium or EOD exit

**Key Observations:**
- QQQ IV 26-41% (elevated) vs SPY IV 15-22% (cycle lows) — consistent with prior scans
- QQQ heavy call AND put volume = two-way uncertainty into FOMC week
- SPY 740-745 put wall = hedging cluster, 745-750 call wall = resistance
- Market movers: extreme small-cap gaps (INHD +3661%, SUNE +420%) — not optionable

**Voice Delivery**: Generated via `cron-voice-deliver.py` script → `MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260609_090534.mp3`

**Risk Note:** 0-1DTE theta decay accelerates sharply. Max hold = DTE - 1 day. Size to 1-2% portfolio risk per trade.