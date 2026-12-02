# Strategy ↔ Script Alignment Audit (2026-07-25)

Lessons from a full audit that found the live trading system was not enforcing its own
strategy rules. Three live defects were actively costing money. Encodes the workflow for
auditing "do the bots actually follow the strategy skill?" — and the specific platform
traps that surfaced.

## The Audit Workflow (do this, not piece-by-piece patches)

When the user asks "make sure X skill aligns with what's running," the failure mode is to
patch individual constants as you find them. Don't. Run the full audit in one pass:

1. **Load the canonical strategy skill** (`germ-strategy`, or whatever the user has named
   it). Extract every number it states. Build a comparison table.
2. **List the live scripts** that should enforce those numbers. For Hermes:
   - `scripts/*.py` (root) AND `profiles/<profile>/scripts/*.py` (mirrored copies)
   - Cron jobs with `script:` set in `cron/jobs.json`
   - On-call scripts invoked by event handlers
3. **For each live script, extract the constants** it actually uses (regex
   `^[A-Z][A-Z0-9_]{2,}\s*=\s*` is a good starting filter).
4. **Diff** the two sets. Flag every disagreement. Flag every value the skill says
   is retired but the code still uses.
5. **Diff script copies.** The root `scripts/` and `profiles/<name>/scripts/` paths
   are duplicate copies of the same file. They drift independently. Always check
   both and bring them back in sync in the same edit.
6. **Diff cron jobs.** Look for `enabled: false` cron jobs whose script is still on
   disk — these are silent failures. A script that ran successfully once and is
   now disabled may have been disabled because it errored, not because it should
   not run.
7. **Run every live script once** to surface the runtime errors that don't show
   up in static analysis. A `SyntaxError` on import is a cron-time `error` status
   that no one sees until you look.
8. **Compile-check** every script (`python -c "compile(open(f).read(), f, 'exec')"`)
   to catch indentation breakage from patches.

If you patch constants without doing steps 1-8 first, the next session will redo
the same audit. The user has had this happen at least three times.

## Specific Defects Found (2026-07-25)

### Live Money-Losing Bug: Moomoo `TrailType.PERCENTAGE` Crash

**Symptom**: `AttributeError: type object 'TrailType' has no attribute 'PERCENTAGE'`
on every moomoo-ruthless-scalper.py exit attempt. Cron was in `last_status: error`
for days, silently.

**Root cause**: The moomoo SDK `TrailType` enum has only `AMOUNT`, `NONE`, `RATIO`.
The correct value is `TrailType.RATIO`, not `PERCENTAGE`. The crash was inside
`place_moomoo_exit` — the exit protection path. **Every Moomoo position opened with
no working trailing stop.**

**Why the skill didn't catch it**: `momentum-scalping-strategy` documents TrailType
as a valid enum, including `PERCENTAGE`, without ever testing it against the installed
SDK. The skill was theoretically correct, the code was empirically broken.

**Fix**: `TrailType.PERCENTAGE` → `TrailType.RATIO` in both copies. Verify by running:
```bash
python -c "from moomoo import TrailType; print(TrailType.RATIO)"
```

**Lesson for skills**: When a skill names a third-party enum/constant, add a
`Verification: python -c "from <pkg> import <Enum>; print(<Enum>.<VALUE>)"`
line. If the import or attribute fails, the skill is wrong.

### Strategy Contradiction: Three Live Scripts, Three Parameter Sets

`germ-strategy` said one thing, three scripts said three others:

| Rule | germ-strategy | ruthless.py (live) | moomoo.py (live) | wolf.py (third copy) |
|---|---|---|---|---|
| Min gap | 30%+ | 5% | 5% | n/a |
| Stop | ATR×3.0 | 10% flat | 10% flat | 10% flat |
| Trail | ATR×3.5 | 3% (broken) | 3% (broken) | ratchet |
| Volume gate (core) | 5x rel-vol | **none** | **none** | n/a |
| Float / catalyst | required | **neither** | **neither** | **neither** |

**Root cause**: Append-only edits across sessions. Each session's parameters were
added without retiring the prior set. Scripts got written against whichever section
the author read last.

**Fix**: Pick one canonical skill (germ-strategy in this case), rewrite its
parameter table to be the single source of truth, and patch every live script +
every other skill to defer to it. Add a pointer header at the top of every other
trading skill that says "parameters are not authoritative in this file; see X."

**Pattern for the canonical skill**: use a markdown table with three columns
(parameter, value, enforced by) so a future audit can grep values in one pass.

### Dual-Path Script Drift

`scripts/ruthless-momentum-scalper.py` and `profiles/hermes-trading/scripts/ruthless-momentum-scalper.py`
are the same file, mirrored. They drift.

**The cancel_order bug**: the root copy had `price=0` (required by moomoo SDK
even for cancel). The hermes-trading copy did not. Result: cancel_order crashed
with `TypeError: ... missing 1 required positional argument: 'price'` on every
cancel attempt in the profile copy.

**Lesson**: After any edit to one copy, run the same edit on the other. Better
yet, make scripts self-symlink or have the cron job call the root copy with a
`workdir` field. The `Cron Jobs Can't Find Scripts` pitfall in the main skill
already documents this; the fix is to NOT have two copies in the first place.

### `decision_log` Module Not in Profile Script Dirs

Adding `from decision_log import log_decision` to a profile copy (`profiles/<name>/scripts/foo.py`)
fails with `ModuleNotFoundError: No module named 'decision_log'` because the module
lives in the root `scripts/` dir, not in the profile's `scripts/`.

**Two fixes**:
1. Copy the module to each profile's `scripts/` dir (simple, no path hacks).
2. Add a `sys.path.insert(0, ...)` hack to the profile copy. Fragile — the
   relative path from `profiles/<name>/scripts/` to `scripts/` is two `..`s,
   easy to get wrong, and breaks if the script is moved.

Prefer option 1.

### Cron `enabled: false` Masking Failures

10 of 11 default-profile cron jobs were disabled. Several had `last_status: error`.
The most critical — `moomoo-ruthless-scalper` — was enabled, erroring every 3 minutes.

**Lesson**: `cronjob list` is not enough. Filter for `enabled == true` AND
`last_status in {"error", None}`. Those are the actively-broken jobs the user
should know about. Surface them as a table with the last 3 errors if available.

### Pre-Existing SDK API Drift (catches the cancel_order bug)

Moomoo SDK's `trade_ctx.modify_order()` requires `price` even for cancel (value ignored).
The root copy had it; the profile copy didn't. A `python -c "import moomoo; help(...)"`
won't show this — you only see it by running the script. **Always smoke-test every
modified script end-to-end after editing, not just compile-check it.**

## Sandbox-Specific Pitfall: Em-Dash in Python String Literals

The `execute_code` sandbox parses the script you send it. If the script contains
the em-dash character (`—`, U+2014) inside a triple-quoted docstring or any other
Python string literal, the sandbox raises:

```
SyntaxError: invalid character '—' (U+2014)
```

This is **not a problem with the file being edited** — it's the sandboxed Python
parser being stricter than CPython on some platforms. Workarounds:

1. Replace `—` with `-` in any string literal that lives inside an `execute_code`
   call. The file on disk can still have em-dashes.
2. Use `chr(0x2014)` if you need an em-dash in the value: `f"scale {label} {chr(0x2014)} ..."`
3. If the file already has em-dashes, edit it with `read_file` + `write_file` or
   `patch` instead of `execute_code`'s `replace()` to avoid the sandbox parser.

The `patch` tool and `write_file` tool do NOT have this restriction — they write
the file as-is to disk. The em-dash only triggers the sandbox parser.

## The Strategy Revision Workflow (replace, don't accumulate)

When the user gives a new strategy spec:

1. Rewrite the canonical skill's parameter table in one pass.
2. Patch every live script's constants in one pass.
3. Append/replace the "Canonical Risk Parameters" block in every other trading skill
   in one pass (regex `^## Canonical Risk Parameters$` to find the section).
4. Delete scripts that no longer match the strategy (and disable their cron jobs).
5. Verify all of the above compiles and the live scripts run clean.

If you do this in a single audit instead of a series of small edits, the user
sees one consistent state instead of watching the system churn. The previous
audit pattern (patch one number, see it break, patch another) produced the
contradictory skill state that triggered this whole session.

## Audit Artifacts to Save

After an audit like this, the durable artifacts are:

- The rewritten canonical skill (germ-strategy).
- A reference file like this one, describing the audit pattern and the specific
  defects that surfaced (so the next audit reuses the workflow).
- A list of deleted scripts + disabled cron jobs (so they don't get re-enabled
  by a future session that doesn't know why they were killed).

Don't save the per-script diff output to memory — the next session can re-run
the audit from this reference. Memory is for state, not history.
