# Header trade tape + dust position rows (verified live 2026-09-10)

## Header trade tape — last 5 closed trades of EVERY desk

- Tiles live in the page header (`<!-- trade notification tiles: last 5 closed trades of EVERY desk, swiping non-stop -->`), fed by `loadTradeTape()` → `/api/data/trade-history?broker=all&limit=N` (payload keys `state`/`count`/`trades`; ~300 trips, per-desk).
- `/api/ledger?limit=500` answers `state: unavailable` on this box (no worker-ledger ingress producer) — never source the tape from it.
- That route is SLOW here: measured `1.895s / 2.123s / 39.019s / 14.178s` (it re-verifies ~47k local fills) while the dashboard's shared `api()` aborts at 20s → the tape silently rendered as unavailable. The fix is a dedicated cadence, not the shared helper: `loadTradeTape()` runs on a **5-minute interval with `timeoutMs: 120000`** (closed trades change far slower than desk balances).
- Tile contract, locked by `scripts/tests/test_dashboard_trade_tape.cjs`: last 5 closed trades of EVERY desk (8 tiles for 5+2+1 desk mix — an empty desk still gets an explicit tile); unparseable exit times are stated as unverifiable, never "0m ago".
- Verify end-to-end without a browser: `curl -c jar --noproxy '*' .../` then `/api/data/trade-history` (session-cookie gated), run the SERVED tape code over the real captured payload, and grep the served HTML (`page=200 bytes=598683`) for `timeoutMs: 120000` / `loadTradeTape`.

## Position rows carry crypto DUST — filter before counting

Account snapshots from `/api/data/desk-snapshots` include leftover crypto rows with `qty = 1e-9` (`1 satoshi`-scale dust) and `market_value = 0`:

| desk | rows | real | dust | equity | cash | deployed |
|---|---|---|---|---|---|---|
| alpaca-1 | 18 | 2 (AAVEUSD, SOLUSD) | 16 | $5,233.68 | $4,467.14 | 14.6% |
| alpaca-2 | 15 | **0** | 15 | $42,719.80 | $42,719.80 | 0.0% |
| alpaca-3 | 9 | 4 (CRNX, SAFT, UTZ, VREX) | 5 | $11,745.71 | $11,625.38 | 1.0% |

Consequences:

- Position counts are inflated — "15 positions" on alpaca-2 was ALL dust with $0 market value (`cash == equity`), i.e. zero deployed capital, not a strategy problem.
- One dust row (DOGEUSD, qty 1e-9) carried a **bogus `unrealized_pl` of +$1,996.60**, so that desk's sum of `unrealized_pl` = +1,996.60 while its true unrealized is ~0. Any position count or unrealized-P&L aggregate must filter `abs(qty) <= 1e-6` first.
- Session P&L computed as `equity - last_equity` is unaffected by dust and matched the desk readout exactly (alpaca-3 +$23.31 on 2026-09-10).
