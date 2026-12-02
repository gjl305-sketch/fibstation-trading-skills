# Top-10 Price-Alert Daemon + Faithful Backtest Validation (2026-08-03)

Session:
- Built a broker-side, always-on price-alert daemon for the top-10 universe
  (Moomoo quote PUSH via OpenD + yfinance fallback, NO Alpaca).
- Validated the GERM strategy with increasing fidelity: naive → +costs →
  +walk-forward → +max-5 concurrency → replay of REAL account fills.

## Top-10 alert daemon (`top10_alert_daemon.py`)

Key points:
- Universe read from `moomoo_scalper_state.json` `last_top10` (fallback
  `logs/last_premarket_rank.json`). Re-poll every 30s; resubscribe on rotation.
- **PRIMARY feed**: Moomoo `OpenQuoteContext` real-time push —
  `set_handler(fn)` + `subscribe(codes, SubType.QUOTE)`. Sub types relevant:
  `QUOTE`, `TICKER`, `ORDER_BOOK`. Ends up on `wss`-style push through OpenD
  (port 11111) — real-time, not the 15-min-delayed Alpaca feed.
- **FALLBACK**: yfinance poll every ~15s for last price (`Ticker(...).fast_info`
  `.get("last_price")`, or `history(period="1d", interval="1m")` tail close).
- Alert rule: per-symbol reference price = first quote seen; fire a `PRICE_ALERT`
  when a symbol crosses `ALERT_PCT` steps (5%, 10%, 15%...), deduped one-per-step.
  Ranks 1-5 → "POSITION", ranks 6-10 → "ROTATION-WATCH".
- Log to `logs/top10_alerts.jsonl` AND `decision_log.jsonl` (`PRICE_ALERT` action)
  so pattern-learner consumes it.
- Single-instance pid-lock (`top10_alert_daemon.pid`) to prevent double-run.

MVP protected patterns (see SKILL.md pitfalls):
- **Delisted-symbol subscribe poison**: `subscribe()` returns -1 if ANY symbol in
  the batch is invalid/delisted. Filter to symbols with yfinance last-price > 0
  before subscribing; keep the rest on the yfinance fallback only.
- **`is_first_push`/handler shape**: `set_handler` callback signature is
  `(code, subtype, data)`; normalize `data` defensively (list-of-dicts OR
  DataFrame) and read `last_price` / `LastPrice` / `price`.

## Faithful backtest validation ladder

Progressive methodology for "does the strategy actually work / never fails":

1. **Naive** (per-symbol, ideal fills): 10% trail, no costs → PF 12x in-sample,
   but in-sample only.
2. **+ Cost model**: slippage 0.25%/side + per-share fees; all trail widths still
   positive (10% PF 9.2x). Costs ~2.5% of avg trade — dampen, not kill, the edge.
3. **+ Walk-forward OOS**: per-symbol time split (60% IS / 40% OOS) testing the
   FIXED rule on unseen data. OOS positive here, but STRONGER than expected —
   flag regime luck (the OOS window contained the monster movers HYFM, FCUV, RITR).
   The conservative prior walk-forward was only PF 1.06x — trust the lower figure.
4. **+ Max-5 concurrent + equity-split sizing**: true portfolio model (aligned
   daily panel, cap `MAX_POS=5`, 10%-of-current-equity whole shares, costs).
   OOS still positive (PF ~19x) — but universe is curated (44 known movers) and
   gap fills are optimistic, so real edge is far thinner.
5. **Real-fills replay**: pull the account's ACTUAL fills, keep every ENTRY
   identical, and re-simulate only the EXIT under different stop variables →
   side-by-side per-trade chart. This is the strongest reality check: on the real
   acct-2 entries, the actual (broken) execution lost -$10.9K (PF 0.03), while the
   fixed 10% trailing was the only rule that turned a profit (+$1.9K, PF 1.35).
   Conclusion: the STRATEGY entries were right; the broken stop EXECUTION was the
   loss — validated by replay, not just theory.

Always pair a backtest with the REAL account numbers (Alpaca REST `/v2/account` +
`/v2/account/portfolio/history` + `/v2/account/activities/FILL`), and surface the
execution-fidelity gap (a −29% day is impossible for a model with 5×10% stops —
so the live loss was broken stops, not a bad strategy).
