# Pair-review checklist — stop-loss / exit-path changes (stop_loss_guardian.py)

Context: the guardian's `sweep()` is the safety net that sells real (paper)
positions. A wrong edit here is the worst possible regression class. Review
any change to the breach/deferral/exit path against these, in order.

## Anatomy (commit ee57dda, 2026-08-25)

- `scripts/stop_loss_guardian.py:104-118` — ratchet: `basis = max(entry, last, hwm)`,
  `target = basis*(1-HARD_STOP_PCT)`, `hard_floor = entry*(1-HARD_STOP_PCT)`.
  `hard_floor` is ENTRY-BASED on purpose and must never move up.
- `:123` — breach condition `pos.last_price <= hard_floor`.
- `:125` — `pct = (last/entry - 1) * 100` (already percent, negative for losses).
- `:133-142` — deferral branch: `if extended and not allow_extended_exit:`.
- `:151` — `adapter.exit_now(dataclasses.replace(pos, qty=pos.owned), extended)`.
- `HARD_STOP_PCT = 0.10` at `scripts/broker_adapters.py:42` (NOT `strategy_core.py`).
- Test harness: `scripts/tests/test_stop_loss_guardian.py` — `FakeAdapter` /
  `NoStopAdapter` with `Position(symbol, qty, avg_entry, last_price)`.

## Review criteria (fail any one → reject)

1. **Sign direction.** Gate must be `pct > NEGATIVE_CONST`. Verify with three
   concrete cases: shallow (-12% → defer), catastrophic (-19% → exit), tail
   (-41% → exit).
2. **Boundary.** "Shallower than -X%" is strict. Don't test the exact boundary —
   clean decimals aren't exact in float (`(8.20/10.00-1)*100 == -17.999…`).
   State the boundary convention in the constant's comment.
3. **Shallow deferral preserved.** The change must only narrow the deferral; a
   -11% breach must still defer. Confirm the existing
   `test_breach_is_deferred_after_hours_by_default` still asserts `deferred`.
4. **Existing-test fixture drift.** The pre-existing deferral test uses a -29.8%
   fixture (DOCS 36.33→25.51) — PAST a -18% threshold. After the fix it flips
   to exit. Fix the FIXTURE to a shallow breach; do NOT flip the assertion, or
   you delete the only shallow-deferral coverage.
5. **Discriminating test.** The only behaviour added is "catastrophic breach +
   extended hours → exit". The proof test MUST set `market_open=False`. A
   `market_open=True` (RTH) catastrophic test passes against UNFIXED code (RTH
   breaches already exit at any depth) — a test that passes before the change
   proves nothing. This is the recurring trap.
6. **Healthy-position exit.** Escape only fires inside `last <= hard_floor`
   (entry-10%). The depth bound narrows deferral, never reaches above hard_floor.
   No path to sell a healthy position — but re-verify the fall-through isn't
   reached from a non-breach branch.
7. **Scope.** The deferral branch is in `sweep()`, shared across alpaca-1,
   alpaca-2 AND moomoo. A moomoo-motivated change also alters Alpaca's extended
   breach behaviour. Say so out loud — don't silently widen scope.
8. **Env-override timing.** Module-level `os.environ.get` reads at import,
   before `load_repo_env()` (setdefault). Lazy-read inside `sweep()`.
9. **Distinct action.** Fall-through reaches `stop_breach_exit` via three paths
   (RTH / allow_extended_exit / catastrophic-extended). Track which one to emit
   `stop_breach_forced_extended`; don't rename the emit globally.
10. **Notifier import.** `from trading.shared.notifier import send_desk_alert`
    then `send_desk_alert(adapter.name, msg)`. Not the top-level `shared.` path
    (`trading/overseer.py:25` uses the broken `from shared.notifier import ...`).

## Soft-cap reality

-18% default cuts the -41% tail "roughly in half", it does NOT cap at -10%. The
deferral band still bleeds -10%→-18%, and the limit-exit can slip past the limit.
This is a deliberate policy trade-off — don't claim it caps "at the hard stop".

## Worktree-mismatch check (applies to any gauntlet/orca review)

Before reviewing, confirm the worktree actually contains the target files the
plan cites. Symptom: plan references `scripts/X.py` but read_file returns "File
not found" while `git status` is clean. Diagnose with `git worktree list`,
`cat .git` (gitdir path), and `git ls-tree HEAD <path>` vs the physical disk.
A worktree created on the repo default base branch ('main') won't carry the
trading-scripts tree even though the branch name matches the task.
