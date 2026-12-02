# Verification and Workspace Integrity

## Requirement evidence ledger

| Requirement | Command/probe | State | Exact evidence | Remaining scope |
|---|---|---|---|---|
| Example | `pytest tests/test_x.py -q` | PASS/FAIL/BLOCKED/NOT RUN | Exit code and retained summary | Follow-up |

## Missing-output retry pattern

1. Record only the observed exit/timeout; do not infer a cause.
2. Rerun the smallest framework-native target with verbose output.
3. If module addressing fails, use discovery with an exact file pattern.
4. Separate commands so an early failure cannot hide later diagnostics.
5. Page the persisted output when a tool supplies a result path.
6. If evidence remains unavailable, mark `BLOCKED`, not a fabricated `FAIL` cause.

## Repository boundary preflight

1. Resolve the intended project path.
2. Resolve the Git top-level separately.
3. If Git resolves to a parent or home directory, do not run broad status, reset, clean, commit, or rollback operations.
4. Use narrow file reads/edits and report the anomaly.

## Newline-preservation preflight

Before editing a large or mixed-ending file, record:

- Byte size.
- Total LF count.
- CRLF count.
- Current diff or backup handle.

After editing, repeat the counts and inspect the diff. If a tiny edit changes most lines, restore the exact original bytes before retrying with a newline-preserving method. Do not convert all CRLF to LF—or vice versa—as a recovery step unless newline normalization is explicitly in scope.

## Reporting

- Say `focused tests passed` unless the complete suite ran.
- List exact commands and observed outcomes.
- Separate implemented, verified, partial, blocked, and not-run work.
- Never describe scaffolding or an unexposed service facade as a completed feature.
