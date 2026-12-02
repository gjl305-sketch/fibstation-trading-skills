# Scalper root-cause fixes (2026-08-03) — reusable debug patterns

Cross-cutting fixes applied to the ruthless Alpaca scalpers + the Moomoo $1M desk.
Each is a *class* of bug that silently kills a momentum scalper; check for these
first when a desk stops opening positions or its stop/exit path stops firing.

## 1. Moomoo `compute_qty()` returned 0 for every price (no NEW positions all day)
Symptom: desk scanned (last_top10 populated) but `trades: 0` and it only managed
leftover positions.
```python
# BAD — floor() makes qty*price STRICTLY less than equity*MIN for every price
qty = floor(equity * MAX / price)
if qty < 1 or qty * price < equity * MIN:
    return 0
# FIXED
qty = int(equity * MAX / price)
if qty < 1: return 0
```
Any `qty*price < equity*K` guard applied AFTER flooring always fails → always 0.
Use whole shares only; drop the post-floor min-notional guard (or apply it to the
pre-floor notional).

## 2. `daily_stats` counters never incremented → "0 trades" forever
Symptom: state shows `trades:0 wins:0 losses:0 pnl:0` even after real fills.
The display reads `daily_stats`, but nothing writes it. Add a `_record_exit(state,
entry, exit, qty)` helper and call it on EVERY exit path (hard stop, rank eject,
EOD flatten, `--eod`) plus `trades += 1` on entry. Verify with a unit test, not by
eyeballing — a still-reading-0 report means the increment was never wired.

## 3. Rotation eject guard that can never fire
```python
if (rank is None or rank > CORE_TOP) and code in core_set:   # BAD
```
A position that fell OUT of the top 5 has `rank > CORE_TOP` AND is NOT in
`core_set` — the `and code in core_set` makes the whole condition always False,
so it never rotates out. Fix: `if rank is None or rank > CORE_TOP:`.

## 4. Alpaca: protective stop armed BEFORE fill confirmation (short risk)
Placing an offsetting SELL stop at entry, before the buy fills, can open a SHORT if
the stop triggers on an unfilled order. Correct flow:
- Arm the protective stop ONLY after a fill is CONFIRMED.
- The authoritative fill confirmation is the broker position endpoint
  (`/v2/positions` qty>0, or Moomoo `position_list_query`), NOT the local ledger —
  `log_fill()` may have ZERO call sites (nothing writes the ledger), so
  `ledger_fills_for()` returns empty and fill-confirmation never fires.
- After arming, VERIFY the stop landed: re-query broker open orders and set
  `protective_stop_verified` only if the stop id is present; otherwise retry next
  cycle.

## 5. Pre-market / after-hours exits must be at/near CURRENT market price
`place_stop_limit()` can be dead code (defined, never called). In extended hours a
plain limit sell AT the stop price sits unfilled when the stock trades above it.
Use a stop-limit (Alpaca: `stop_limit`, `extended_hours=True`, TIF day) or a limit
order at the current market price (Moomoo: `fill_outside_rth=True`, TIF day).

## 6. Canonical current GERM strategy (source of truth 2026-08-03)
- 10% FIXED hard stop AND 10% trailing stop (never changes)
- NO profit target, NO scale-outs, NO ratchet ladder
- NO ATR stops, NO MACD/RSI confirmation exits
- Whole shares only
Ride winners until the trailing stop exits. Any script still using the 30% target,
ATR stops, or a ratchet ladder is running a RETIRED strategy.
