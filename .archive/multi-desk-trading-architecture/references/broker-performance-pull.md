# Broker-truth per-desk performance pull (Alpaca)

Recipe for "analyze each desk's trade performance" from the broker's own fill records. D1 (`desk_trades`/`desk_decisions`) holds orders and decisions, NOT realized P&L — fills are the ground truth.

## Steps

1. Load the working `.env` (key=value; strip quotes) into os.environ with `setdefault` — never clobber real env.
2. Account key map (broker_adapters.py `ACCOUNTS`): alpaca-1=`ALPACA_API_KEY`/`ALPACA_SECRET_KEY`, alpaca-2=`ALPACA_LIVE_DATA_API_KEY`/`ALPACA_LIVE_DATA_SECRET_KEY`, alpaca-3=`ALPACA_API_KEY_3`/`ALPACA_SECRET_KEY_3` (3 not present locally — worker secret only).
3. `/v2/account` → equity/cash; `/v2/positions` → open positions (market_value, unrealized_pl); `/v2/portfolio/history?period=3M&timeframe=1D` → equity curve.
4. `/v2/account/activities?activity_types=FILL&after=<since>&direction=asc&page_size=100` paginated — page_size MAX 100 (`500` → HTTP 422 `tried to set the page size to 500, but the maximum is 100`), page via `page_token` = last row's `id`. Old path `/v2/account_activities` is dead (404).
5. FIFO-match fills per symbol: buys into a deque, sells pop matched qty; realized P&L = (sell_price − buy_price) × qty per matched pair; leftover buys = open exposure, unmatched sells = pre-window positions (report, don't panic).
6. Aggregate: realized, win rate, profit factor, avg win/loss, median hold (sell_ts − buy_ts), per-day P&L, per-symbol P&L.

## Analysis pitfalls

- Median hold ~16s with 15% win rate = spread bleed, not a strategy: crypto scalping on 1-min bars paying 14–70bps spreads.
- Equity deltas vs realized P&L don't reconcile: check unrealized markdowns on leftover positions (PEPE/MEME/DOT remnants) and account resets before claiming a desk lost money on trades.
- Crypto fills use `BTC/USD`-style symbols (slash); Alpaca crypto qty is a decimal string — never round-trip through float for sell qty.
- Fills cap: a 40-page × 100 loop caps at 4,000 fills; if hit, extend with `after` moving forward before claiming the window is complete.
- A desk with no local key (alpaca-3) can still be assessed from D1: `desk_daily_logs` equity series, `desk_decisions` action counts (EXIT spam + NO_TRADE = stuck in recovery, zero BUY = never traded), `desk_events` (protection_mismatch kinds).
