# Alpaca Options Chain Cron Scan — 2026-06-09 08:21 ET

## Market Context
- **QQQ**: $721.73 (+2.3% vs prev $705.38)
- **SPY**: $742.71 (+0.7% vs prev $737.45)
- **Divergence**: QQQ outperforming SPY by +1.6% — strong rotational bias into NASDAQ/tech

## Scan Parameters
- Underlyings: QQQ, SPY + market movers (top gainers: INHD +3661%, SUNE +420%, but low liquidity)
- Expiry range: 2026-06-09 to 2026-06-23 (0-14 DTE)
- QQQ strikes: 680-760 | SPY strikes: 700-780
- Feed: indicative

## Greeks Availability (Validated)
| Expiry | QQQ Chain Snapshot | SPY Chain Snapshot |
|--------|-------------------|-------------------|
| 0DTE | ❌ Zero contracts with Greeks/IV | ❌ Zero contracts with Greeks/IV |
| 1DTE | ✅ Available (725C, 726C, 724C, 723C) | ✅ Available (740P, 742P, 741P, 738P, 746C) |
| 2DTE | ⚠️ Not in first page (paginated) | ⚠️ Not in first page (paginated) |

**Key finding**: 1DTE Greeks **are present** in chain snapshot for both QQQ and SPY (contrary to 06-08 mid-day scan where only 2+ DTE had Greeks). The indicative feed appears to populate 1DTE Greeks overnight/pre-market.

## QQQ Qualified Setups (1DTE Calls)

| Contract | Strike | Δ | IV | θ | Vol | Spread | Bid/Ask | Score |
|----------|--------|---|-----|---|-----|--------|---------|-------|
| QQQ260610C00725000 | 725 | 0.37 | 20.9% | -1.53 | 6,140 | 1.5% | 2.01/2.04 | ★★★★★ |
| QQQ260610C00726000 | 726 | 0.33 | 21.1% | -1.47 | 2,901 | **1.2%** | 1.69/1.71 | ★★★★☆ |
| QQQ260610C00724000 | 724 | 0.42 | 20.3% | -1.54 | 1,661 | 3.0% | 2.29/2.36 | ★★★☆☆ |
| QQQ260610C00723000 | 723 | 0.47 | 19.7% | -1.53 | 3,107 | 2.2% | 2.64/2.70 | ★★★☆☆ |

**Top Pick**: 725C — highest volume (6,140), clean delta 0.37, tight spread
**Alt Pick**: 726C — tightest spread (1.2%), slightly further OTM for better R/R

## SPY Qualified Setups (1DTE Puts)

| Contract | Strike | Δ | IV | θ | Vol | Spread | Notes |
|----------|--------|---|-----|---|-----|--------|-------|
| SPY260610P00740000 | 740 | -0.41 | 35.1% | -2.61 | **15,100** | 2.7% | Put wall / hedge zone |
| SPY260610P00742000 | 742 | -0.47 | 35.6% | -2.71 | 11,265 | 3.6% | |
| SPY260610P00741000 | 741 | -0.44 | 35.1% | -2.65 | 11,237 | 2.2% | |
| SPY260610P00738000 | 738 | -0.35 | 34.6% | -2.46 | 9,135 | **1.2%** | Tight spread |
| SPY260610P00743000 | 743 | -0.50 | 37.0% | -2.82 | 7,307 | 2.1% | High IV |

**Observation**: SPY put volume concentrated at 738-743 strikes = institutional hedging at/above current price (742.71). IV 34-37% = expensive protection.

## 0DTE Volume Leaders (No Greeks in Chain)
**QQQ 0DTE**: 720C (52,664 vol), 715P (48,788), 710P (38,393), 720P (30,712)
**SPY 0DTE**: 743C (86,190), 740P (75,242), 745C (74,001), 742P (59,020)

→ 0DTE is pure gamma scalping flow, no directional edge without Greeks

## Rotational Divergence Signal — **CONFIRMED**

| Signal | QQQ | SPY | Interpretation |
|--------|-----|-----|----------------|
| **Bullish Rotation** | Heavy 1DTE calls (725C 6.1k, 726C 2.9k) | Heavy 1DTE puts (740P 15k, 742P 11k) | **Risk-on tech** — long QQQ calls, avoid SPY |

This matches the pattern documented in skill: "QQQ bullish 2-3DTE calls vs SPY bearish 1DTE puts = institutional rotation into NASDAQ." Today it compressed to **1DTE both sides** — same divergence, tighter timeframe.

## Execution Plan (Top 3)
1. **QQQ 725C Jun10** (1DTE) — Primary: Δ0.37, IV 20.9%, vol 6,140, spread 1.5%
   - Entry: ~$2.025 mid | Target: +25-50% intraday | Stop: -50% premium | Max hold: EOD
2. **QQQ 726C Jun10** (1DTE) — Tight spread: Δ0.33, IV 21.1%, vol 2,901, spread **1.2%**
   - Entry: ~$1.70 mid | Same targets | Better R/R if gap continues
3. **SPY 740P Jun10** (1DTE) — Hedge only: Δ-0.41, IV 35.1%, vol 15,100
   - **High IV warning** — only for portfolio hedge, not directional

## Data Files
- QQQ chain page 1: `chatcmpl-tool-84adfd747ef343b5.txt` (200 contracts, token: REPLACE_WITH_PAGINATION_TOKEN)
- SPY chain page 1: `chatcmpl-tool-8e0e35f75f86eb66.txt` (200 contracts)
- SPY chain page 2: `chatcmpl-tool-bbea592d336686e5.txt` (200 contracts, token: REPLACE_WITH_PAGINATION_TOKEN)
- Snapshot verification: `mcp_alpaca_get_option_snapshot` for 4 QQQ 1DTE calls — all returned full Greeks

## Voice Alert Delivered
`tts_20260609_082101.mp3` — 2-sentence summary of top 3 setups + rotational divergence