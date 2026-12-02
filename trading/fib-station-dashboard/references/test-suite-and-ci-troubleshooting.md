# Fib Station Test Suite & CI Troubleshooting

Running the repo's pytest suite is part of maintaining Fib Station. These are the
gaps and pitfalls that cost the most time, in the order they bite.

## Run the suite from the right root

CI runs pytest from the `hub/` working directory with paths like
`scripts/tests/...` and `overseer/...`. Locally you run from the repo root with
`hub/scripts/tests/...` and `hub/overseer/...`. Both work; the path in the
command differs. Do not conclude a test file is missing just because the path
does not match what CI shows.

```
# local, from repo root
python -m pytest hub/scripts/tests hub/overseer hub/server/tests hub/bridge/tests -q

# what CI does, from hub/
python -m pytest scripts/tests/... -q
```

## Collection errors are almost always missing dependencies

A burst of collection errors across unrelated modules — e.g.
`ModuleNotFoundError: No module named 'alpaca'` and `No module named 'rfc8785'`
— is an environment gap, not code defects. Install the repo's own pinned
manifest before diagnosing anything else:

```
cd hub && python -m pip install -r scripts/fib-runtime-requirements.txt pytest
```

`alpaca-py` supplies the `alpaca` module. Re-run; collection errors should drop
to zero. Only then do the remaining failures represent real code problems.

## Windows-only `os.fsync` failure on read-only handles

`os.fsync(fd)` on a handle opened read-only (`open(path, "rb")`) raises
`OSError: [Errno 9] Bad file descriptor` on Windows. It works on Linux, so cloud
CI passes while the user's Windows machine fails — the same test is green in
cloud and red locally.

In `hub/overseer/research_frame.py` the journal is reopened after gzip close to
fsync the trailer. Fix by opening in append mode, which is non-destructive and
gives a writable descriptor:

```python
# fails on Windows
with journal.open("rb") as durable:
    os.fsync(durable.fileno())

# works everywhere
with journal.open("ab") as durable:
    os.fsync(durable.fileno())
```

Confirm the platform split before changing anything:

```
with open(p, 'rb') as f: os.fsync(f.fileno())   # Errno 9 on Windows
with open(p, 'ab') as f: os.fsync(f.fileno())   # OK
```

This one-line fix cleared 56 failing tests in one run. When a large block of
failures shares a single traceback line, fix that line first — do not chase the
individual test names.

## Test isolation: module-level singletons leak past monkeypatched roots

A fixture that monkeypatches module globals (`_DAILY_PACKET_ARCHIVE_ROOT`,
`_DAILY_PACKET_LIVE_ROOT`, `_DAILY_PACKET_RECORDS`) does NOT isolate a
module-level singleton that the lookup consults first. `_daily_packet_lookup`
checks `_DAILY_JOURNAL` before the archive root, so on a developer machine with
real `hub/state/` data the real journal shadows the fixture — wrong byte count,
wrong `source`, `available` when the fixture expects `not_found`.

Patch the singleton too:

```python
monkeypatch.setattr(module, "_DAILY_JOURNAL",
                    module.DailyWorkingLog(tmp_path), raising=False)
```

Rule: when a fixture patches module roots but the code reads a module-level
object first, patch that object as well. These tests pass in clean cloud CI and
fail on a machine that has real state — that asymmetry is the tell.

## A recovered test asserting a retired artifact format

Restored/recovered tests can carry assertions from an older repo state while the
production writer has since changed what it emits. The failure reads as "file
missing" and looks like a broken writer; it is usually a stale assertion. Do not
add a second writer for the retired format — fix the assertion.

Prove what production actually emits before touching the writer. Run the real
function against a temp root in a standalone probe and dump the tree:

```python
import tempfile
from pathlib import Path
tmp = Path(tempfile.mkdtemp())
# replicate the fixture: patch the module roots, pin _DAILY_JOURNAL,
# clear _CANONICAL_ARCHIVE, seed _DAILY_PACKET_RECORDS with the record
out = server._finalise_due_daily_packets(now=end)
print({k: out[k] for k in ("finalised", "archived", "errors")})
for p in sorted(tmp.rglob("*")):
    if p.is_file():
        print(p.relative_to(tmp), p.stat().st_size)
```

Then find when the artifact path or format changed:

```
git log --oneline -S"_DAILY_PACKET_ARCHIVE_ROOT" -- hub/scripts/windows_fib_station_server.py
git show <commit> -- hub/scripts/windows_fib_station_server.py | grep -E "^[-+].*(json|archive)"
```

Current daily-packet archive reality (after the canonical gzip adapter landed):

| Artifact | Location |
|---|---|
| raw journal | `_DAILY_JOURNAL._path(desk, day)` — `.jsonl` |
| markdown | beside the journal: `_DAILY_JOURNAL._path(desk, day).with_suffix(".md")` |
| compressed archive | `_DAILY_PACKET_ARCHIVE_ROOT/<desk>/<day>.jsonl.gz` |

The packet payload lives in the journal's `eod` section — that is what
`_daily_packet_lookup()` serves as `source="archive"`. The plain `.json` read in
`_daily_packet_lookup()` is dead legacy fallback; nothing writes it, so a test
asserting it can never pass.

Assert idempotency by comparing the gzip's bytes and `st_mtime_ns`, not the text
of a `.json`. Assert archive presence with `rglob("*.jsonl.gz")`, not
`rglob("*.json")` — the latter matches nothing and silently passes.

## Verify a claimed prior fix against disk before continuing

A handoff or compaction summary saying "the fixture now mocks `_DAILY_JOURNAL`"
is not evidence the patch is on disk. Read the file and grep for the change
before re-running the suite; a stale claim sends you debugging a fix that was
never applied. Confirm the patch exists, then confirm the test actually passes —
two separate checks.

## Distinguish state bleed from logic bugs with one probe

Run the single failing test in isolation, then the whole file:

```
python -m pytest "path/to/test_file.py::test_name" -q
python -m pytest path/to/test_file.py -q
```

Fails isolated AND in file → logic bug. Passes isolated, fails in file → state
bleed between tests. This probe prevents rewriting test logic when the real fix
is a missing monkeypatch.

## Size-guard debt pattern

`test_overseer_ledger.py` enforces a 500-line limit per module with a
`LINE_LIMIT_ALLOWANCE` dict of per-file overrides. Pre-existing debt is pinned at
its CURRENT size, not given a blanket pass — growth still fails the guard. When
touching a module that already exceeds the limit, add its current line count to
the allowance with a comment saying why; never delete or loosen the guard
itself.

## Separate pre-existing failures from your own

Before claiming a fix caused a failure, check whether the failing test touches
code you changed. Size-guard failures in untouched files and missing-package
errors are pre-existing. Report them as such rather than folding them into your
change's risk surface.
