# Midday Momentum Scan — 2026-06-29 (11:45 AM ET)

**Session:** Regular market hours (market open, 11:45 AM ET)
**Scanner:** `premarket-alert.py` (extended to cover market hours)
**Discovery:** 3 bugs found and fixed (see below)

## Bugs Fixed in premarket-alert.py

1. **Column index swap (critical)**: `float_shares` used `vals[9]` (avg_volume_10d_calc) instead of `vals[7]` (float_shares_outstanding). `rel_vol` used `vals[7]` (float) instead of `vals[8]` (relative_volume_10d_calc). Caused nonsensical volume ratios (e.g. "326375x").

2. **Time window too restrictive**: Original code only scanned premarket (4-9:30 AM) and early market (9:30-10:59 AM). Extended to include afternoon session (12-4 PM ET).

3. **Header label static**: Always said "PREMARKET ALERT" regardless of session. Changed to dynamic: "LIVE MOMENTUM" for early market, "AFTERNOON MOMENTUM" for afternoon.

## Results — 6 Quality Setups Found

### #1 — NASDAQ:UPC (Score 85)
- Price: $13.14 | Float: 326K | Move: +344.1% | Vol: 18x
- Entry: $13.14 (380 shares) | Stop: $12.68 | T1: $14.20 / T2: $14.46 / T3: $15.12
- Status: Already extended 344%. Exhaustion risk high.

### #2 — NASDAQ:TNMG (Score 85)
- Price: $1.13 | Float: 1.9M | Move: +131.6% | Vol: 313x
- Entry: $1.13 (4,424 shares) | Stop: $1.09 | T1: $1.22 / T2: $1.24 / T3: $1.30
- Status: Strong volume. Micro float. Well-defined levels.

### #3 — NASDAQ:DCOY (Score 85)
- Price: $10.17 | Float: 513K | Move: +84.3% | Vol: 1601x
- Entry: $10.17 (491 shares) | Stop: $9.81 | T1: $10.98 / T2: $11.19 / T3: $11.70
- Status: 1600x volume is extreme. Watch for exhaustion after such extreme volume.

**Note:** All 3 top picks are already up 84-344% by 11:45 AM. These are live momentum plays that have already run. Late entry carries significant exhaustion risk. Proper premarket entry (before 9:30 AM ET) is ideal for catching these moves early.

## Delivery
- Voice alert sent via Telegram Bot API (sendAudio) to @Germtime (chat 8219703246)
- Text report auto-delivered via cron HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram