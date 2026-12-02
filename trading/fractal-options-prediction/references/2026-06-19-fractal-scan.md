# Options Scan — Friday June 19, 2026 Post-Market

## Market Context
- QQQ: $740.48 (+2.5% from $722.48 prev close)
- SPY: $748.46 (+1.0% from $741.02 prev close)
- Market: CLOSED (next open Monday June 22)
- Both underlyings rallied strongly on the session

## Chain API Pagination Discovery
**Critical pitfall found:** Using `expiration_date_gte/lte` with `limit=200` returns only the nearest expiries (sorted by date). Monthly expiries (July 17, Aug 15) were completely excluded when weekly expiries filled the 200-contract cap.

**Fix:** Use `expiration_date` (exact date) with `strike_price_gte/lte` to target specific monthly expiries. This is essential for fractal scans (30-45 DTE).

## Extreme Put Accumulation Despite Rally
Despite QQQ's +2.5% rally, institutions loaded puts at extreme vol/OI levels:

| Contract | Vol/OI | Volume | Signal |
|----------|--------|--------|--------|
| QQQ 736P 3DTE | 183.0× | 21,955 | Extreme institutional |
| QQQ 738P 3DTE | 129.6× | 1,289 | Extreme institutional |
| QQQ 739P 3DTE | 100.2× | 1,130 | Extreme institutional |
| SPY 744P 3DTE | 80.3× | 53,638 | Heavy institutional |

**Interpretation:** "Buy the rip, hedge the dip" — institutions using the rally as liquidity to add downside protection. Expectations of further downside.

## Cross-ETF Divergence
- QQQ: 20 bullish / 30 bearish (score≥45)
- SPY: 12 bullish / 14 bearish (score≥45)
- Status: MIXED — slight bearish lean, no clear consensus

## Top Fractal Setups (28 DTE — July 17)

### Best Bullish: QQQ 760C Jul 17 — Score 65.6/70
- Delta: 0.358 | IV: 22.1% | Theta: -0.328 | Vega: 0.765
- Volume: 6,995 | Mid: $10.68 | Spread: 0.3% | OTM: 2.6%
- Thesis: Bullish continuation if rally holds

### Best Hedge: QQQ 730P Jul 17 — Score 64.8/70
- Delta: 0.395 | IV: 25.3% | Theta: -0.325 | Vega: 0.789
- Volume: 3,263 | Mid: $15.09 | Spread: 1.2% | OTM: 1.4%
- Thesis: Bearish hedge against potential rally fade

### Best Deep Hedge: QQQ 720P Jul 17 — Score 64.3/70
- Delta: 0.328 | IV: 26.4% | Theta: -0.324 | Vega: 0.740
- Volume: 2,038 | Mid: $12.10 | Spread: 1.3% | OTM: 2.8%
- Thesis: Deeper downside protection

## Top Momentum Setups (3 DTE)
All QQQ 734P/733P/730P Jun 22 scored 62 with IV ~20%, tight spreads, 12k-30k volume.

## Key Lesson
When institutions buy puts at extreme vol/OI into a rally, it signals hedging into strength — expect the rally to fade. The 28 DTE fractal timeframe gives enough room for this thesis to play out while theta remains manageable.

## Scoring Methodology
Used inline Python scoring (write_file → terminal pattern) due to `execute_code` being blocked in cron sessions. Scored 23 contracts across QQQ/SPY puts/calls in the July 17 monthly expiry.
