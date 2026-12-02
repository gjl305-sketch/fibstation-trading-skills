# Scanner Scripts Reference

## fast-market-scanner.py
- **Data source**: TradingView `/america/scan` endpoint
- **Usage**: `python fast-market-scanner.py --tier [peak|active|quiet|penny] [--penny]`
- **Output**: Formatted table of movers, silent if nothing found
- **Rate limit**: ~2 req/sec, includes retry with backoff on 429s
- **Dependencies**: stdlib only (urllib, json, argparse)

### Tier Profiles
| Tier | Price Range | Min Change | Volume | Mcap |
|------|------------|------------|--------|------|
| peak | $0.50-$50 | >5% | >100K | <$5B |
| active | $1-$30 | >8% | >200K | <$2B |
| quiet | $2-$20 | >10% | >300K | <$1B |
| penny | $0.10-$5 | >15% | >50K | <$100M |

## fast-crypto-scanner.py
- **Data source**: CoinGecko `/api/v3/coins/markets` (NOT TradingView — that returns empty)
- **Usage**: `python fast-crypto-scanner.py [--min-change 3] [--limit 15]`
- **Output**: Gainers/losers with 1h and 24h change, silent if nothing found
- **Dependencies**: stdlib only

## premarket-gappers.py
- **Data source**: TradingView `/america/scan` (premarket-specific columns)
- **Usage**: `python premarket-gappers.py [--limit 15] [--min-gap 10]`
- **Filters**: Price $1-$50, mcap <$20B, premarket change > threshold
- **Note**: This is the original premarket scanner, kept as backup

## breakout-smallcaps.py
- **Data source**: TradingView `/america/scan`
- **Usage**: `python breakout-smallcaps.py [--limit 12] [--min-change 0] [--max-price 20]`
- **Filters**: Price <$20, mcap <$5B, sorted by change %

## market-gapper-breakout-scanner (agent-driven, added 2026-06-05)
- **Cron job**: Created via `cronjob create` with `*/3 * * * 1-5` schedule
- **Runs every 3 minutes** Mon–Fri, all trading hours — no hardcoded symbols
- **Data source**: TradingView `/america/scan` POST with dynamic filters to find gappers + unusual volume
- **Agent filters applied**: gap >5%, relative volume >3x, price $0.20-$50, spread <5%, mcap <$10B
- **Key difference from fast-market-scanner.py**: This is agent-driven (not no_agent) so it can use MCP tools for snapshot verification, compute RSI/MACD from bar data, and apply custom filters beyond what the TradingView API natively supports
- **Output**: Suppresses with [SILENT] when nothing qualifies

## Known Issues
1. **TradingView crypto**: `/crypto/scan` returns `{totalCount: 0}` — use CoinGecko instead
2. **Alpaca scripts**: `small_cap_gappers.py` and `crypto_movers.py` need `ALPACA_API_KEY` + `ALPACA_SECRET_KEY` in env. If missing, use TradingView/CoinGecko-based scripts instead.
3. **Cron script paths**: Can silently corrupt between sessions. Always verify `script` field in cron job config after creation.
4. **Windows path in bash**: When running via `terminal` (git-bash/MSYS), use forward-slash MSYS paths (`/c/Users/...`) not Windows backslashes (`C:\\Users\\...`). Backslashes get mangled by bash escaping.
5. **Market specific**: The `/america/scan` endpoint covers US exchanges. There is no `/crypto/scan` endpoint that works.