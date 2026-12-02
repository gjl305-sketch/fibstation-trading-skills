---
name: trading-safety-code-review
description: Review stop-loss/exit/risk-cap changes for safety.
---

# Trading Safety-Code Review

Second pair of eyes on changes to code that **sells real positions** — stop-loss
guardians, exit paths, risk caps, EOD flatten, trailing-stop logic. The worst
possible regression here is *not* a bug that loses money slowly; it is a change
that exits a **healthy** position by accident, or one that lets a position keep
bleeding because a guard silently defers. Review with that bias.

## When to Use

- Pair-reviewing a change to `stop_loss_guardian.py`, `crypto_scalper.py`,
  `moomoo_stop_watcher.py`, EOD-flatten, or any exit/risk-cap path.
- A handoff plan hands you `file:line` references and asks for a second pair of
  eyes before codex (or another agent) merges.
- A test fails under a change and you must say whether it is a regression or
  pre-existing.

## The five review criteria (apply to every such change)

1. **Does the core logic actually fire, with the right sign and boundary?**
   - Trace the escape/trigger path end-to-end: does the new condition actually
     fall through to the exit, or does it stop at a `continue`/defer?
   - Sign of the comparison against a negative constant is the #1 trap (see
     `trading-pitfalls` — "deferral depth bound"): `loss_pct > -0.18` means
     "shallower than -18%". A flipped sign inverts the behaviour entirely.
   - Check the boundary is deliberate, and flag float landmines: `(8.20/10.0 - 1)*100`
     is `-17.999999…`, not `-18.0`, so never write a test at the exact threshold.

2. **Does it preserve deliberate existing behaviour?** A change that adds a
   bound must only alter the *catastrophic* tail, not the shallow case it was
   meant to leave alone. If a test that previously asserted "deferred" now
   asserts "exited" because its fixture accidentally crosses the new threshold,
   that is the fix working — **change the fixture to a shallow value, never flip
   the assertion** (flipping it deletes the shallow-deferral coverage).

3. **The invariant must not move.** Ratchet / high-water marks, entry-based hard
   floors, "cancel before sell" ordering — these are load-bearing and out of
   scope by design. Confirm the diff does not touch them (byte-identical).

4. **Are the tests real discriminators?** See "Prove the test discriminates"
   below. A test that passes against the *unfixed* code proves nothing.

5. **Could this exit a healthy position?** The escape must only fire *inside*
   the breach/risk condition (e.g. `last <= hard_floor`). If the change narrows
   a defer branch, confirm it never reaches positions above the floor.

## Verify the tree actually contains what the plan references

A handoff plan / PR cites files by path. Before reviewing, confirm those files
EXIST in the tree you were pointed at — a worktree can be created on the wrong
base branch (`main` instead of the feature branch) and silently lack the code
the plan describes:

```bash
git rev-parse HEAD && git branch --show-current
git ls-tree --name-only HEAD <dir>     # does the file exist in HEAD?
git status --short                     # working tree matches HEAD?
```

If the plan cites `scripts/foo.py:133` and that file is absent, you are looking
at the wrong tree — stop and say so, rather than reviewing a plan against a
codebase that does not contain it. (This exact mistake cost a full cycle in a
multi-agent gauntlet.)

## Prove a failing test is pre-existing, not a regression

When a test goes red under the change, the question is "did THIS change break
it, or was it already broken?" Do not argue it from code-reading — prove it:

```bash
git stash push -- path/to/changed_file     # revert only that one file
# run the specific failing test(s) against HEAD
git stash pop                               # restore the change
```

- Still fails after stash → pre-existing, out of scope for the change.
- Passes after stash, fails with the change → real regression.

Stash only the file under review, never a bare `git stash` (reverts everything,
can collide with in-flight work). Confirm the pop restored it
(`git status --short <file>`).

## Prove the test discriminates (the "passes against unfixed code" trap)

For a bug fix, the proof test must FLIP the exact behaviour that changed. The
trap is a test that passes both before and after:
- Identify the ONE behaviour the fix adds, then assert it in the exact
  condition that distinguishes it. Example: a fix that only changes the
  extended-hours path must be tested in extended-hours mode (`market_open=False`),
  not RTH — an RTH version of the same assertion already passed pre-fix.
- Verify the direction yourself: re-read the pre-change logic and confirm the
  assertion would FAIL there. Do not trust the author's "it failed before" —
  earlier the same day a "proof" test passed against unfixed code.

## Common traps (detail lives in `trading-pitfalls`)

- **Sign of a negative constant** — `pct` is already negative for losses.
- **Env override read at module import is dead** — a module-level
  `float(os.environ.get("FIB_X", default))` reads before `load_repo_env()`;
  read it lazily inside the sweep/run function instead.
- **One-shot meta-gated backfill is irreversible** — if a migration writes a
  computed value guarded by a "did this already run" key, a wrong value never
  re-runs. On the authoritative ledger/P&L store this needs a hard look, not a
  "better than zero" pass.

## Broker-order coverage audits: normalize before declaring a missing stop

A position-to-protective-order audit is a **read-only safety check**, not permission to create, cancel, or replace orders. Before declaring a position unprotected:

1. Filter out dust quantities according to the desk's documented threshold.
2. Normalize broker symbols at the comparison boundary. For Alpaca crypto, positions can be `LINKUSD` while orders are `LINK/USD`; compare an uppercase key with `/` and `-` removed.
3. Match the normalized symbol **and** the exit side (`sell` for a long position, `buy` for a short) **and** an acceptable working status such as `new`/`accepted`.
4. Report both the count and the exact unmatched normalized keys. If representation is the only mismatch, correct the audit—not the broker order.

This avoids escalating a safe, working stop into an accidental replacement or cancellation solely because two broker endpoints serialize the same asset differently.

## Cross-references

- `trading-pitfalls` — the symptom/root-cause/fix reference for the specific
  sign/env/import traps; this skill is the review *procedure* on top of it.
- `verification-discipline` — the general "evidence before claims" gate (this
  skill's git-stash and discriminator techniques are the code-review specialism).
