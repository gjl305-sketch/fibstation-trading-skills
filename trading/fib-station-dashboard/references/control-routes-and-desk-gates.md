# Adding control surfaces and per-desk gates to Fib Station

Use when adding a new command/API surface to the port-5000 server (bot-mode
switches, remote toggles) or adding an entry gate across the three desk scalpers.

## Per-desk mode gates (auto / manual)

- Put shared state in ONE module under `trading/shared/` with a persisted JSON state
  file (e.g. `scripts/state/bot_mode.json`) exposing `all_modes()`, `mode(desk)`,
  `set_mode(desk, value)`, `toggle(desk)`, `enabled(desk)`. Validate desk and value
  at the boundary; return `{ok, previous, current}` or `{ok:false, error}`.
- Gate ONLY the new-entry phase (Phase 2 BUY loop) in each scalper. Keep scanning,
  stop management, and exits live in manual mode — the gate means "no new risk",
  not "desk goes dark". Log a decision row on skip so the cycle is auditable.
- Desk ids are `alpaca-1`, `alpaca-2`, `moomoo`. Patch all three scalpers; verify
  each with `python -m py_compile` after editing. Watch for indentation errors:
  an `if/else` wrapping a `for` body needs the whole body re-indented, and a bare
  `continue` must actually sit inside a loop.

## Adding a local-only mutation route to `do_POST`

1. Add the path to BOTH the `_has_local_session()` and `_has_valid_csrf()` bypass
   tuples near the top of `do_POST`. Without this a plain local `curl -X POST`
   returns 403 `local_session_required` / `csrf_token_required`, which looks like a
   broken route but is the session gate working as designed.
2. Put the POST handler before the catch-all 404, parse `body.get(...)` with
   `str(...).strip().lower()`, validate, and return a status matching `result.ok`.
3. GET routes go in the GET handler's `_route_hermes` chain (which dispatches on
   the local variable `path`). A GET check placed inside `do_POST` will never fire —
   match the method block first.
4. Import the shared module at server top-level behind a try/except and set a
   `_MODULE_AVAILABLE` flag; serve 503 with an explicit error when unavailable.

## Cron wiring for a subpath script

`resolve_script_path` in `scripts/cron/fib_cron.py` only searches `scripts/` and
`desks/<desk>/`. A script at `trading/shared/foo.py` is not found unless the
resolver also tries `os.path.join(root, script)` when the script string contains a
path separator. Add that candidate, then verify:
```python
print(fc.resolve_script_path({'script': 'trading/shared/foo.py'}))
```

## Verify before declaring done

- GET route returns current state; POST set + toggle mutate it; GET reflects change.
- Reset state to the safe default (`auto`) after testing — never leave a desk paused.
- Server CODE changes need a process restart; static `index.html` changes do not.
  After restart confirm with `/api/health` and a GET of the new route, not by
  assuming the background relaunch worked. Shell-level background wrappers
  (`nohup`/`setsid`/`&`) are rejected by the terminal tool — use its native
  `background=true` parameter instead.
