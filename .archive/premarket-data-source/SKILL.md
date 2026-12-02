---
name: premarket-data-source
description: Route pre-market scans via Moomoo rank, not TradingView.
metadata:
  hermes:
    tags: [trading, premarket, moomoo, tradingview, market-data, scanner]
---

# Pre-Market Data Source Routing

Correct live data source for US equity market scans depends on MARKET PHASE.
The single biggest mistake: using TradingView's scanner API for pre-market reads.

## Core Rule
| Market phase (ET) | Correct source | Why |
|---|---|---|
| Pre-market (4AM-9:30AM) | **Moomoo `get_us_pre_market_rank`** | TradingView returns STALE previous-session data |
| Regular (9:30AM-4PM) | TradingView `/america/scan` | Accurate once market is open |
| After-hours (4PM-8PM) | Moomoo rank/after-rank | TV also unreliable here |

## The Stale-TradingView Pitfall (CRITICAL)
TradingView `/america/scan` during pre-market returns symbols/prices from the
PREVIOUS session (yesterday's close), NOT today's live pre-market movers.

Verified 2026-08-03: TV showed FCUV +517% and did not list HYFM at all, while
the real pre-market leader was HYFM +530%. The user's Webull matched Moomoo,
not TradingView. User correction (verbatim): "why do you keep trying tradingview,
its premarket" — pre-market must use Moomoo.

Symptom to watch for: pre-market scan returns prices identical to a scan made
earlier / tickers that have since died or reversed. Cross-check against the
user's broker screener (Webull etc.) if a call is disputed.

## Moomoo Pre-Market Rank API
```python
from moomoo import OpenQuoteContext, RET_OK, RankSortDir
ctx = OpenQuoteContext(host='127.0.0.1', port=11111)  # OpenD must be running + logged in
ret, (all_count, df) = ctx.get_us_pre_market_rank(
    sort_dir=RankSortDir.DESCENDING,  # DESCENDING = gainers, ASCENDING = losers
    count=200,
)
ctx.close()
```
- DataFrame columns: `security` (`US.HYFM`), `name`, `pre_market_price`,
  `pre_market_change_ratio`, `pre_market_turnover`, `pre_market_volume`,
  `close_price`, `change_ratio`, `change_amount`.
- `pre_market_change_ratio` is a FRACTION: `pct = ratio*100 if abs(ratio)<=1.0 else ratio`.
- `RankSortDir` uses `ASCENDING`/`DESCENDING` (NOT `ASC`/`DESC`).

## Per-Phase Router Pattern
Put the phase decision inside the scanner function so one call serves both
windows, with auto-fallback:
```python
now_et = datetime.now(ZoneInfo("America/New_York"))
et_min = now_et.hour*60 + now_et.minute
if 4*60 <= et_min < 9*60+30:                    # pre-market
    gainers = scan_premarket_moomoo(top_n=TOP_N)
    if gainers:                                  # live Moomoo
        return gainers
    log.warning("Moomoo returned 0; falling back to TradingView")
# regular hours (or fallback): TradingView
gainers = scan_tradingview()
```

## Integration into Momentum Scalpers
When wiring Moomoo pre-market into a scalper whose regular-hours path uses
TradingView:
- Return a `source` key (`source='moomoo'`) in each gainer dict so downstream
  filters can branch.
- Moomoo rows have NO `rel_volume`. The scalper's `rel_volume >= 5x` gate would
  drop them all — branch to gate on pre-market dollar volume instead for
  `source=='moomoo'` rows.
- Keep per-account state/ledger/decision logs separate (`*_acct2` files for a
  second account desk).

## Account-Specific Credential Loading
For a second Alpaca account desk, give the script its own `_load_*_creds()`
that reads the account's keys from a `.env` file, so a cron can run the `.py`
directly WITHOUT a wrapper env-injection (cron `.sh`/`.bat` path handling on
Windows is fragile — `.bat` runs as Python, and bash path mangling breaks
backslashes; a self-loading `.py` is the robust route).

## Repo of Working Code (this environment)
- `C:\Users\germi\AppData\Local\hermes\scripts\premarket_scanner_moomoo.py`
- `...\scripts\premarket_moomoo.py` (library wrapper)
- `ruthless-momentum-scalper.py`, `moomoo-ruthless-scalper.py` route through it
