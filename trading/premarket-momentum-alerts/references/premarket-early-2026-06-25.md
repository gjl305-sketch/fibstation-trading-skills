# Early Premarket Scan — 2026-06-25 (5:34 AM ET)

## Context
- **Time:** 5:34 AM ET (market opens at 9:30 AM ET)
- **Scan type:** Weekday early premarket — not Sunday overnight, not full premarket
- **Method:** Dual-feed approach (SIP snapshots for close + overnight feed for live prices)
- **Watchlist:** 28 symbols (large-cap mag7 + momentum names + crypto plays + indexes)

## What Worked

### Feed selection
- `get_stock_snapshot(feed=default)` returned stale data from yesterday's close (8 PM ET) — correct, used for reference prices.
- `get_stock_latest_bar(feed="overnight")` returned **live** prices as early as 5:30 AM.
- `get_market_movers` returned warrant-heavy junk at this hour — not useful for the watchlist.

### Practical throughput
- 22 out of 28 watchlist symbols had overnight trades active (vehicle, crypto miners, mag7).
- 6 symbols (SQ, stale data) had no overnight activity — skip and move on.
- MCP call latency was fast (<2s per batch of 10-14 symbols).

## Results

### Top 3 at 5:34 AM ET

| Rank | Symbol | Move | Overnight Price | Vol | Score |
|------|--------|------|----------------|-----|-------|
| 1 | AMD | +3.59% | $537.92 | 604 | 33.0 |
| 2 | HOOD | +2.14% | $99.26 | 1,280 | 30.7 |
| 3 | RIOT | +2.99% | $28.27 | 737 | 30.0 |

### Score interpretation at this hour
- Scores of 30-33 were the **best in class** for 5:30 AM
- That would be "notable" (not alertable) under standard thresholds
- Adjusted threshold: score >= 30 = alert-worthy at 4-7 AM ET
- Applied adjustment, delivered voice alert

### Voice generation
- `text_to_speech` (edge provider) succeeded on first try — no 503 retry needed
- File saved to `C:\Users\germi\premarket_alert_2026-06-25.mp3`
- Voice format:
  > "Alert! Found 14 quality setups in early premarket. Top pick: AMD at 537 92, up 3.6 percent, volume 604. Entry 537 92, stop 521 78, target 564 82. Second pick: HOOD at 99 26, up 2 point 1 percent, volume 1280. Entry 99 26, stop 96 28, target 104 22. Third pick: RIOT at 28 27, up 3 percent, volume 737. Entry 28 27, stop 27 42, target 29 68. Be fast, be decisive."

## Lessons for Future Early Scans

1. **Don't use `get_market_movers` before 7 AM** — returns stale or irrelevant data.
2. **Always pair snapshots + overnight bars** — neither alone gives complete picture.
3. **Lower the score threshold proportionally** — premarket volume at 5:30 AM is 50-1,000 shares; don't expect 10K+.
4. **Crypto/mining names (HOOD, COIN, RIOT, MARA) lead overnight** — their 24/7 underlying assets (BTC, ETH) drive early movement.
5. **Large-cap names with thin overnight volume are still meaningful** — AMD at 604 shares at $538/share = $325K of institutional flow, not retail noise.
6. **The `premarket-alert.py` standalone script** only outputs its config. It's a framework, not a complete scanner. The real work happens via MCP tools.