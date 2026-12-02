---
skill: premarket-momentum-alerts
kind: session-log
date: 2026-06-14
---

# Sunday 8 PM ET premarket scan — 2026-06-14 run log

## Market context
- Date run: Sunday, June 14, 2026 (~8 PM ET)
- Monday premarket session date on Alpaca overnight feed: `2026-06-15`
- Alpaca `get_clock()` would report closed because it tracks regular hours only.

## Step-by-step execution

1. **Loaded skills**: `premarket-momentum-alerts`, `low-float-catalyst-strategy`, `momentum-scalping-strategy`, `stocks`.
2. **Fetched universe with `mcp_alpaca_get_market_movers`** (`market_type="stocks"`, `top=25`).
   - Result showed large % movers, but `last_updated` was `2026-06-12T23:59:00Z` — **stale Friday close data**.
   - Symbols were heavily warrants / OTC sub-penny tickers.
   - Treated the list as a candidate universe only.
3. **Got overnight snapshots** with `mcp_alpaca_get_stock_snapshot(feed="overnight")` for the top 25 symbols.
   - Only a subset returned live `2026-06-15T00:00:00Z` daily bars.
   - Filtered to symbols whose `dailyBar.t` matched the current overnight session.
4. **Ran `sunday-premarket-scan.py`** against the overnight snapshots.
   - No TradingView screener file was available, so the script fell back to `dailyBar.v / prevDailyBar.v` for relative volume.
   - yfinance was already installed; float lookups succeeded.
5. **Verified catalysts** with `mcp_alpaca_get_news(symbols="UBXG,CUPR,CAST,VSME", start="2026-06-12")`.
   - News returned successfully (Alpaca news was connected this session).
   - Headlines matched the overnight moves: CUPR Nasdaq compliance, CAST DIRECTV expansion, VSME AI/debt deal.
   - UBXG had no specific headline; marked as momentum-only / catalyst unverified.
6. **Generated voice alert** via `text_to_speech`.
   - First call failed with `edge` provider HTTP 503.
   - Retried the same text and succeeded.
   - Lesson: transient TTS failures from cron are worth one quick retry.
7. **Delivered** via cron auto-delivery, embedding `MEDIA:<path>` in the response body.

## Candidates found (score ≥ 50)

| # | Symbol | Price | Gap % | Float | Rel Vol | Score | Catalyst |
|---|--------|-------|-------|-------|---------|-------|----------|
| 1 | UBXG | $7.51 | +64.3% | 0.59M | 103.7x | 75 | unverified / AH mover |
| 2 | CUPR | $3.56 | +25.8% | 0.92M | 349.8x | 70 | Nasdaq compliance regained |
| 3 | CAST | $1.63 | +189.4% | 16.28M | 147.9x | 65 | DIRECTV expansion |
| 4 | VSME | $2.54 | +95.4% | 2.70M | 3.8x | 50 | AI Smart Living + debt deal |

## Key takeaways

- **Use `get_market_movers` only as a candidate universe on Sunday night.** Its timestamps can lag the live overnight feed by days. Always confirm each candidate has a current `feed="overnight"` snapshot for the new session.
- **Check `dailyBar.t` date.** If it is not the current overnight session date, the symbol is not actively trading Sunday night.
- **Alpaca news can work Sunday night.** When it does, verify catalysts and include the headline in the text alert; when it fails, fall back to "catalyst unverified".
- **`text_to_speech` may return provider 503 from cron.** A single retry often succeeds; if it keeps failing, fall back to text-only delivery.
- **Relative volume caveat.** The script used prior-day ratio because no TradingView relative-volume file was provided. Prior-day ratios can be distorted when Friday volume was very thin; cross-check absolute share count and 30-day average when voice wording is prepared.
