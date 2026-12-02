# Cron Scan: 2026-06-09 11:58 ET (15-min Scheduled)

## Summary
Successfully scanned QQQ/SPY options using **direct Alpaca REST API** (not MCP tools). Key finding: **v1beta1 data API snapshots endpoint WORKS** — contradicts prior session's 404 claim.

## Underlying Context (11:55 ET)
- **QQQ**: $700.39 (prev close $716.05, -2.2%) | Daily vol 611k
- **SPY**: $730.50 (prev close $739.24, -1.2%) | Daily vol 1.17M

## Critical API Discovery
| Endpoint | Status | Notes |
|----------|--------|-------|
| `GET https://data.alpaca.markets/v1beta1/options/snapshots` | ✅ **WORKS** | Returns Greeks, IV, dailyBar, quotes for specific option symbols |
| `GET https://paper-api.alpaca.markets/v2/options/contracts` | ✅ **WORKS** | Returns full option contract list with OI, strikes, expiries |
| `GET https://data.alpaca.markets/v1beta1/options/contracts` | ❌ 404 | Not available on data API |
| `GET https://paper-api.alpaca.markets/v2/options/snapshots` | ❌ 404/empty | Not available on trading API |

**Correction to prior session**: The v1beta1 snapshots endpoint on data.alpaca.markets IS accessible and returns full Greeks/IV. The 404 was likely due to wrong version path or parameter format.

## 0DTE Scan (Jun 9 expiry) — Greeks/IV MISSING (Expected)
| Contract | Type | Strike | Last | Vol | OI | Bid/Ask | Spread |
|----------|------|--------|------|-----|----|---------|--------|
| QQQ260609C00700000 | Call | 700 | 4.81 | 12.4k | — | 2.63/2.67 | 1.5% |
| QQQ260609P00700000 | Put | 700 | 2.07 | 115k | — | 4.61/4.64 | 0.6% |
| SPY260609C00730000 | Call | 730 | 3.50 | 12.0k | — | 2.28/2.29 | 0.4% |
| SPY260609P00730000 | Put | 730 | 1.45 | 199k | — | 2.44/2.45 | 0.4% |
| **SPY260609P00735000** | **Put** | **735** | **3.95** | **201k** | — | **5.80/5.83** | **0.5%** |
| **SPY260609P00740000** | **Put** | **740** | **8.20** | **208k** | — | **10.15/10.21** | **0.6%** |

**Key 0DTE Signal**: Extreme SPY put hedging at 730-740 strikes = **607k total put volume** (institutional downside protection)

## 3DTE Scan (Jun 12 expiry) — Greeks/IV PRESENT ✅
### QQQ (IV 38-44% elevated)
| Contract | Delta | IV | Vol | Theta | Premium | Spread | Score |
|----------|-------|-----|-----|-------|---------|--------|-------|
| QQQ260612C00695000 | 0.58 | 43.6% | 211 | -1.84 | ~$13.5 | 1.0% | 48 |
| QQQ260612C00700000 | 0.50 | 41.8% | 904 | -1.79 | ~$10.4 | 1.5% | 50 |
| **QQQ260612C00705000** | **0.42** | **39.5%** | **10.3k** | **-1.66** | **~$7.6** | **1.7%** | **54** |
| **QQQ260612C00710000** | **0.35** | **39.0%** | **3.3k** | **-1.54** | **~$5.6** | **1.2%** | **56** |

### SPY (IV 20-26% cycle lows)
| Contract | Delta | IV | Vol | Theta | Premium | Spread | Score |
|----------|-------|-----|-----|-------|---------|--------|-------|
| SPY260612C00725000 | 0.62 | 26.5% | 128 | -1.16 | ~$9.8 | 1.3% | 52 |
| SPY260612C00730000 | 0.51 | 24.1% | 1.9k | -1.10 | ~$6.4 | 0.5% | 58 |
| **SPY260612C00735000** | **0.38** | **23.2%** | **2.9k** | **-1.00** | **~$4.0** | **1.0%** | **61** |
| **SPY260612C00740000** | **0.25** | **21.6%** | **9.7k** | **-0.77** | **~$2.1** | **0.5%** | **62** |

## Top 3 Actionable Setups (7-Factor Model)

### 1. SPY 740C Jun 12 (3DTE) — Score 62/70 ★★★
- **Delta 0.25** | **IV 21.6%** | **Vol 9.7k** | **Spread 0.5%** | **Theta -$0.77** | **Premium ~$2.09**
- **Catalyst**: SPY IV at cycle lows, extreme 0DTE put hedging (607k vol) = oversold hedge unwind potential
- **Entry**: $2.05-2.10 | **Stop**: $1.05 (50% decay) | **Target**: $3.15 (50% gain) | **Max Hold**: Jun 11

### 2. SPY 735C Jun 12 (3DTE) — Score 61/70 ★★★
- **Delta 0.38** | **IV 23.2%** | **Vol 2.9k** | **Spread 1.0%** | **Theta -$1.00** | **Premium ~$3.97**
- **Catalyst**: Better delta for directional move, IV still at cycle lows, tight 1% spread
- **Entry**: $3.95-4.00 | **Stop**: $2.00 | **Target**: $6.00 | **Max Hold**: Jun 11

### 3. QQQ 710C Jun 12 (3DTE) — Score 56/70 ★★
- **Delta 0.35** | **IV 39.0%** | **Vol 3.3k** | **Spread 1.2%** | **Theta -$1.54** | **Premium ~$5.65**
- **Catalyst**: NASDAQ rotation thesis (SPY put hedge divergence), QQQ 705C 10k vol shows call interest
- **Entry**: $5.60-5.70 | **Stop**: $2.80 | **Target**: $8.50 | **Max Hold**: Jun 11
- **Note**: Elevated IV (39%) = wider expected move, faster theta decay

## Rotational Divergence Confirmed (Again)
| Signal | QQQ | SPY | Interpretation |
|--------|-----|-----|----------------|
| **Bullish Rotation** | Elevated IV (38-44%), call vol 10k+ at 705 | Extreme 0DTE put wall (607k at 730-740), IV cycle lows (20-26%) | **Risk-on tech** — long QQQ/SPY calls, avoid puts |

**Action**: Favor long calls on both (SPY better risk/reward due to low IV), avoid put side.

## Voice Alert Generated
`C:\Users\germi\AppData\Local\Temp\hermes_voice_2cbv0t50.mp3` — "Options scan complete. Top 3 setups: SPY 740 call June 12th, SPY 735 call June 12th, QQQ 710 call June 12th. Key divergence: SPY zero D T E put hedging extreme at six hundred seven thousand volume versus QQQ elevated I V. Rotational NASDAQ bullish bias."