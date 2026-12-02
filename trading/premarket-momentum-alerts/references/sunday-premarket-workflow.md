---
Session: 2026-06-14 Sunday premarket bot execution
Skill: premarket-momentum-alerts
---

# Sunday Premarket / Overnight Scanning — Field Notes

## Effective market-open timing
- Alpaca's `get_clock()` reports regular-hours open/close only. For the Sunday night premarket window, it may say the market is closed even when overnight trading is active.
- The Sunday 8 PM ET window aligns with Alpaca's "overnight" US-equity feed for 24-hour-eligible symbols. Use `feed="overnight"` on `get_stock_snapshot`.
- `feed="boats"` is the Blue Ocean raw feed; it returned `HTTP 403: subscription does not permit querying BOATS data` in this environment. Prefer `overnight` unless the account has BOATS access.

## Data source triad used
1. **Alpaca MCP `get_market_movers`** — initial gainers list (watch `last_updated`; may lag even when overnight snapshots are live).
2. **Alpaca MCP `get_stock_snapshot` (`feed="overnight"`)** — current price, OHLCV, and previous close for the ratio.
3. **yfinance `Ticker.info` / `history()`** — float shares and 30-day average volume, since Yahoo web `quoteSummary` endpoints returned 404/401 without a crumb session.

## Watchouts from this session
- **Thin prior-day volume can distort the Alpaca volume ratio.** For example, `CAST` showed a prior-day Alpaca volume of only ~4,900 shares, producing a 64× ratio, while the 30-day average volume produced a more actionable ~27.5× ratio. Prefer 30-day average for the voice alert.
- **Yahoo Finance `floatShares` via the web scraper broke** (`v11/finance/quoteSummary` returned 404). `yfinance` handled the same source successfully in this environment.
- **Catalyst check via Alpaca `get_news`** returned empty for the top movers on Sunday night. A news-less >100% move still qualifies as an early-mover alert, but the text alert should note the missing catalyst so the trader verifies it before entry.

## Voice template used

```text
Sunday premarket alert! [Symbol] gapping [X]%, float [Y] million, volume [Z]x. Early mover detected.
```

Cron auto-delivery: append `MEDIA:<absolute_path>` to the final response body. The gateway delivers the MP3 natively to Telegram.

## Symbols flagged this session
- `CAST` — FreeCast, Inc.; +140.7%; float ~16.3M; 30d volume ~27.5×.
- `UBXG` — U-BX Technology Ltd.; +64.3%; float ~0.59M; 30d volume ~23×.
- `CUPR` — Cuprina Holdings; +64.7%; float ~0.92M; 30d volume ~27.4×.
