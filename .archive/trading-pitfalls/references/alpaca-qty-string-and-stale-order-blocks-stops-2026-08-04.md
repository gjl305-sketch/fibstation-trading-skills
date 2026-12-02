# Alpaca `qty` string crash + stale-order 403 — stops silently never armed (2026-08-04)

Live debugging session: user reported "check agent wake up on account events... no
stop losses are working, pre market." Two stacked Alpaca paper-account bugs kept
protective stops from ever being placed while a held position bled. This is the
full diagnosis sequence with the exact live-error evidence.

## Environment
- Account 1 (Alpaca paper, `PK6S4`), script `ruthless-momentum-scalper.py` (+
  `-acct2.py` copy, + Desktop refactor copy) — three independent copies, not symlinks.
- Cron: `ruthless-premarket` runs `*/3 4-9 * * 1-5`, wraps via `ruthless-premarket.py`
  (`runpy` + `FORCE_SCAN_SOURCE=moomoo`).
- Time of bug: pre-market (08:46 ET, `is_open: false`).
- Held: ENSC 1658 sh @ 0.4299, -3.47%. Only open order was a raw MARKET SELL 1592 sh.

## Bug 1 — raw `qty > 0` TypeError crashes reconcile before stop arming
`GET /v2/positions` returns `qty` as a string (`"1658"`). The reconcile loop did:
```python
if sym in alpaca_positions and alpaca_positions[sym]["qty"] > 0:
```
→ `TypeError: '>' not supported between instances of 'str' and 'int'` every cycle.
The `_ensure_protective_stop()` block that follows in `execute_cycle()` never ran,
so NO stops were armed and the position was invisible to the arming path.
Fix (coerce everywhere):
```python
if sym in alpaca_positions and float(alpaca_positions[sym].get("qty") or 0) > 0:
```
Already-correct patterns (`held_qty = float(alp["qty"])`,
`float(alp.get("qty") or 0) > 0`) were fine — only the bare form bites.

## Bug 2 — pre-market stop_limit → 422 (Alpaca blocks, not a code typo)
After fixing the crash, `_ensure_protective_stop()` reached the extended-hours
branch and fired `place_stop_limit(..., extended_hours=True, tif="day")`.
Alpaca rejects it:
```
HTTP 422: {"code": 42210000, "message": "stop_limit orders are not eligible for extended hours trading"}
```
Pre/after-hours protective order must be a **LIMIT sell** at the stop level with
`extended_hours: true` (trailing/stop/stop-limit are not eligible extended hours).
Same rule applies to the extended-hours hard-stop exit path — also switched from
stop-limit to limit-at-market. (This is already the documented Alpaca rule — the
new lesson is that the live code had regressed to stop-limit and was silently
rejected every cycle.)

## Bug 3 — stale open order holds qty → protective order 403
Even with a valid limit sell, the order was rejected:
```
HTTP 403: {"code": 40310000, "available": "66", "existing_qty": "1658",
 "held_for_orders": "1592", "message": "insufficient qty available for order
 (requested: 1658, available: 66)",
 "related_orders": ["d8bb740e-..."], "symbol": "ENSC"}
```
A raw MARKET SELL 1592 sh (`extended_hours: false`, stuck in `new`) was holding
`qty_available` down to 66. Every full-position protective sell got 403.
Fix: `DELETE /v2/orders/{stale_id}`, then re-run the cycle. After cancel,
`qty_available` returned to 1592.

## Verified end state
- Scripterun exit 0, no TypeError, no 422/403.
- Bought TNMG 2640 @ 0.35, ELPW 9082 @ 0.10 (limit buys, extended hours, awaiting fill).
- Stops arm automatically the cycle after a fill confirms (by design — never
  sell-stop before the buy fills, to avoid an accidental short).

## Audit checklist before claiming "stops armed"
1. `GET /v2/positions` — held, `qty_available == qty` (no held_for_orders).
2. `GET /v2/orders?status=open` — an actual `trailing_stop` (RTH) or `limit` at
   stop level + `extended_hours: true` (pre/after) exists for the symbol.
3. Run `python ruthless-momentum-scalper.py` once with creds to confirm no
   traceback at the reconcile line.
