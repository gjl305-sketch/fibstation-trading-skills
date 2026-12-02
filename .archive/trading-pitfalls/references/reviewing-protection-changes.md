# Reviewing stop-loss / protection-code changes

Methodology + concrete findings from reviewing the "stop-the-bleed" patch (fib-stop-bleed-2).
Complements the "Stop-loss guardian — deferral depth bound" section in the main SKILL.md
(which covers the sign/timing traps of the P0 fix itself). This file covers how to REVIEW
such changes and the adjacent single-source-of-truth / ledger risks the review surfaced.

## Review-methodology traps (each one burned a cycle)

1. **Prove the test discriminates — fail before, pass after.** A test only proves the fix
   if it FAILS against unfixed code. The trap: a test that asserts behaviour that ALREADY
   worked passes against unfixed code and proves nothing. Concrete case: the
   catastrophic-extended-exit test MUST use `market_open=False` (extended hours). Written
   with `market_open=True`, RTH breaches already exit at any depth, so the test passes
   before AND after — exactly the "test that passes against unfixed code" mistake that
   already burned a prior session. Verify by `git stash push -- <src file>`, re-run the new
   test (must go RED), `git stash pop`.

2. **Stash-prove a failure is pre-existing, not a regression.** When a scoped run surfaces
   failures, do NOT assume the patch caused them. `git stash push -- <source file>`, re-run
   the failing tests, `git stash pop`. If they still fail against clean HEAD they are
   baseline. (Real case: `test_trade_history_moomoo_pairing.py::MoomooRoundTripPairingTests`
   fails on the ledger `round_trips()` path regardless of the dust-skip patch — a contract
   failure, not a regression.) This is the only clean way to separate "regression" from
   "pre-existing contract failure."

3. **The "could this exit a HEALTHY position" check is the first question.** For any
   stop-loss / protection change, confirm the new exit path only fires inside
   `last_price <= hard_floor`, where `hard_floor = entry * (1 - HARD_STOP_PCT)` is
   ENTRY-based and never the ratchet basis. A depth-bound change that only *narrows* the
   deferral branch cannot reach a position above the floor. A sign-flipped bound CAN
   (defer-deep / exit-shallow = sell a mildly-underwater position, hold the -41% one).

4. **Shared-scope check.** A change inside `sweep()` runs for ALL accounts, not just the
   one the plan names. The P0 depth bound was framed as moomoo-only but also changes
   alpaca-1/alpaca-2 extended-hours breach behaviour. Usually a defensible safety
   improvement, but it is a scope expansion the human should sign off on.

## Single-source-of-truth: HARD_STOP_PCT is defined twice

- `scripts/broker_adapters.py:42` — imported by `stop_loss_guardian.py:46` (the live one).
- `trading/shared/strategy_core.py:33` — orphan; never read by the guardian.

Both `0.10` today; nothing enforces agreement. The stop formula `entry * (1 - HARD_STOP_PCT)`
is recomputed inline in >=3 places (guardian `hard_floor`, guardian `target`,
strategy_core.stop_price). The plan doc itself cited the wrong location
(`scripts/strategy_core.py:47` — the file is `trading/shared/strategy_core.py`, constant at :33).
This is the user's recurring #1 concern (single source of truth): when reviewing stop-loss
code, grep for the constant and flag every duplicate definition.

## Ledger realized_pnl backfill risks (P2)

- **Unguarded `json.loads` over all historical rows at startup.** 
  `bridge/ledger_store.py:_trade_case_realized_pnl` does `json.loads(row["payload_json"] or "{}")`
  with no try/except. The `_migrate()` backfill runs it over EVERY historical `trade_case_id`
  on first construction, inside `with db:` (transactional). One malformed payload ->
  `_migrate` throws -> rollback -> the `trade_case_realized_pnl_backfill_v1` meta key never
  commits -> every subsequent construction re-attempts and fails. Persistent startup failure.
  Fix: wrap the `json.loads` (skip row or treat as `{}`). `payload_json or "{}"` only handles
  NULL, not a non-null malformed string.
- **Long-only reconstruction.** Sides handled: `{buy, buy_to_open, buy_to_cover}` open and
  `{sell, sell_to_close}` close. `sell_to_open`/`buy_to_close` (short legs) match neither and
  are silently dropped, corrupting realized P&L. Long-only desk today, so document the
  assumption + `else: continue` explicitly.
- **One-shot meta-gate.** The backfill runs exactly once; a wrong value is permanent (re-run
  requires deleting the meta key). The old state was all-zero, so it is strictly an
  improvement — but "better than zero" is not the bar for the authoritative ledger.
