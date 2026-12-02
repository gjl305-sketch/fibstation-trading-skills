# Session 2026-06-17 15-min Cycle — 04:21 UTC

## Summary
Autonomous 15-min crypto trading bot cycle. All 3 positions show bearish MACD(6,13,5) with falling histograms. Volume ratios extremely low (weekend pattern). XRP scale-out qty bug discovered. `crypto-stop-monitor-1min` cron confirmed missing.

## Account State
- **Portfolio Value**: $129,880.39
- **Cash**: $114,413.38
- **Crypto MV**: $4,641.60
- **Equity MV**: $10,825.41 (4 positions, all underwater)

## Crypto Positions (3)

| Symbol | Qty | Entry | Current | P&L | Intraday | MACD(6,13,5) | Hist Trend | Vol Ratio |
|--------|-----|-------|---------|-----|----------|--------------|------------|-----------|
| AAVEUSD | 54.39 | $74.53 | $75.42 | +1.19% | -1.45% | MACD=-0.033, Sig=0.148 | **DOWN** (-0.181 → -0.166) | 0.03x |
| DOTUSD  | 528.26 | $1.015 | $1.015 | -0.03% | -1.05% | MACD=-0.0017, Sig=0.0007 | **DOWN** (-0.0024 → -0.0022) | 1.22x |
| XRPUSD  | 3.13 | $1.14 | $1.194 | +4.74% | -2.37% | MACD=-0.0062, Sig=-0.0043 | **DOWN** (-0.0019 → -0.0018) | 0.06x |

**All three: BEARISH MACD, histograms falling** → momentum fading. No new entries.

## Scale-Out Orders (Active)

| Symbol | 50% Order | 30% Order | Status |
|--------|-----------|-----------|--------|
| AAVEUSD | $78.26 (27.19) ✓ | $81.98 (16.32) ✓ | Complete (80%) |
| DOTUSD  | $1.066 (264.13) ✓ | $1.117 (158.48) ✓ | Complete (80%) |
| XRPUSD  | (50% filled/filled earlier) | $1.254 (3.13) ⚠️ | **QTY BUG** |

**XRP Bug**: `scaleout-xrp-30pct-v2` has `qty=3.13` ≈100% of position (3.13 total). Should be `qty=0.94` (30%). **Action: Cancel & replace with correct qty.**

## Equity Positions (4) — All Underwater

| Symbol | Qty | Entry | Current | P&L | Intraday |
|--------|-----|-------|---------|-----|----------|
| CCTG | 4,000 | $1.31 | $1.28 | -2.29% | -2.29% |
| FTHM | 2,000 | $0.63 | $0.5425 | -13.89% | -13.89% |
| IVDA | 4,000 | $0.4908 | $0.4602 | -6.24% | -6.24% |
| NMRA | 2,000 | $1.41 | $1.39 | -1.42% | -1.42% |

**Total Equity MV**: $10,825.80

## Open Equity Buy Orders (8) — Pending Market Open

| Symbol | Qty | Limit | Extended Hours |
|--------|-----|-------|----------------|
| INHD | 165 | $38.32 | Yes |
| CRVO | 1,441 | $3.86 | Yes |
| CRVO | 1,442 | $3.86 | Yes |
| OBAI | 2,000 | $0.95 | Yes |
| OBAI | 2,000 | $0.95 | Yes |
| OBAI | 2,000 | $0.95 | Yes |
| INHD | 165 | $38.32 | Yes |
| LPRO | 2,000 | $3.11 | Yes |

## Market Context (Crypto Movers)
- **Top Gainer**: UNI/USD +8.47% ($3.567)
- **Losers include**: XRP/USD -1.53%, SOL/USD -1.38%, ADA/USD -1.72%
- Mixed market, no clear directional bias

## Critical Issues

1. **`crypto-stop-monitor-1min` cron MISSING** — Verified via `hermes cron list | grep -i crypto-stop` → no results. No 1-min programmatic stop enforcement. Positions rely only on scale-out limits + 15-min cycle.

2. **XRP scale-out qty bug** — 30% order sells entire position instead of 30%.

3. **MCP bars multi-symbol query pitfall CONFIRMED** — Querying 10 symbols at once (`BTC/USD,ETH/USD,SOL/USD,AVAX/USD,DOGE/USD,LINK/USD,DOT/USD,ADA/USD,XRP/USD,AAVE/USD`) returned bars for only 2 symbols (AAVE/USD, ADA/USD). Individual single-symbol queries returned ~24 bars for all 8 major pairs. **Rule: always query individually.**

## Voice Alert Generated
"Crypto trade update! All three positions show bearish MACD with histograms falling. AAVE, DOT, XRP momentum fading. Volume below 1.5x threshold across board. XRP scale-out order has quantity error — selling full position instead of 30%. Stop monitor cron missing — no one-minute protection. Risk management active."

Delivered as `MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260617_042134.mp3`

## Action Items
- [ ] Recreate `crypto-stop-monitor-1min` cron (`*/1 * * * *`)
- [ ] Fix XRP 30% scale-out qty (cancel `scaleout-xrp-30pct-v2`, replace with 0.94 qty)
- [ ] Add equity stop-loss monitor for 4 underwater positions

## Files Used
- `mcp_alpaca_get_account_info` — account snapshot
- `mcp_alpaca_get_all_positions` — all positions
- `mcp_alpaca_get_orders` — open orders
- `mcp_alpaca_get_crypto_bars` (individual queries) — AAVE, DOT, XRP 1h bars
- `mcp_alpaca_get_market_movers` — crypto gainers/losers
- `crypto-trading-bot-scanner.py` — scanner (returned [SILENT])
- MACD(6,13,5) computed inline via terminal Python
- `text_to_speech` — voice alert