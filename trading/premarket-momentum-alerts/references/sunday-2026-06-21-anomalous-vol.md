# Sunday 2026-06-21 Anomalous Volume Example

## Key Finding: ADTX prior-day volume distortion

Despite a 127% overnight gap, ADTX scored only 40/100 due to volume ratio being near-zero (0.1x).

### Numbers:
- Gap: +127.3% ($0.008 → $0.014)
- Overnight volume: 20,954,758 shares  
- Prior-day volume: 208,647,910 shares (208M!)
- Volume ratio: 0.1x (misleadingly low)

### Why this happens:
ADTX traded 208M shares on Friday (2026-06-18), making any normal overnight volume look like a "ratio collapse." The prior-day ratio method fails when the prior session was anomalous.

### Red flag pattern:
- Gap ≥ 50% but volume ratio < 2x
- Or: gap impressive but prevDailyBar.v > 100M
- Action: Treat as watchlist-only, not alertable

### Scoring adjustment for this case:
Since ADTX had 127% gap (25 pts) and 0.56M float (15 pts), it scored:
- vol: 0 (ratio < 1)
- mom: 25 (>100% gap)  
- float: 15 (<1M)
- Total: 40 (below Sunday alert threshold of 50)

Without float bonus, ADTX would score 25 - emphasizing why volume confirmation is critical.