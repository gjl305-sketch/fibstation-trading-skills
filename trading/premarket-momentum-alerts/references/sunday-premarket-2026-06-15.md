---
Session: 2026-06-15 Sunday overnight premarket scan
Skill: premarket-momentum-alerts
---

# Sunday overnight premarket scan — 2026-06-15

## Context
- Run at ~01:11 ET Monday (the overnight session was already active; Alpaca's regular-hours clock showed CLOSED).
- `mcp_alpaca_get_market_movers` returned stale Friday-close data (`last_updated` 2026-06-12T23:59Z).
- Live quotes and volume came from Alpaca snapshots with `feed="overnight"`.

## Scan recipe used
1. Alpaca REST `/v1beta1/screener/stocks/movers?top=50` for candidate symbols.
2. Alpaca REST `/v2/stocks/snapshots?symbols=...&feed=overnight` for price, spread, and previous-close volume.
3. `yfinance` for float shares.
4. Score combines gap%, float, relative volume, spread, and absolute dollar move.

## Results
| # | Symbol | Price | Gap% | Float | Rel Vol | Spread | Score | Catalyst |
|---|--------|-------|------|-------|---------|--------|-------|----------|
| 1 | **CAST** | $1.63 | +189.4% | 16.28M | 123.1x | 1.23% | 85 | FreeCast DIRECTV expansion |
| 2 | **UBXG** | $7.51 | +64.3% | 0.59M | 6.5x | 2.96% | 72 | IT after-market movers list |
| 3 | **VSME** | $2.56 | +96.9% | 2.70M | 1.2x | 0.39% | 60 | AI Smart Living + debt deal |
| 4 | **CUPR** | $3.73 | +31.8% | 0.92M | 3.7x | 5.32% | 55 | Regained Nasdaq compliance |

## Voice alert
Generated via `text_to_speech` and embedded with a `MEDIA:` tag for Telegram auto-delivery.

## Gotchas
- `get_clock()` reports CLOSED during the overnight session because it tracks regular hours; rely on `feed="overnight"` snapshots for live data.
- 30-day average volume was distorted by recent blow-up days (e.g., CAST's Friday volume was ~208M shares), so the script prioritized the previous-day volume ratio for Sunday surge measurement.
- Catalysts were verifiable via `mcp_alpaca_get_news`.
