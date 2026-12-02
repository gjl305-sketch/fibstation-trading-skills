# Long-Lived SDK Context Cleanup — Why Your Bot Hangs After Returning

## TL;DR

When a Python cron script imports an SDK that spawns a **non-daemon** background thread (Moomoo, Alpaca legacy stream, websocket clients, etc.), the script will **never exit** after `main()` returns — even if your `main()` function completed successfully and printed its output. The interpreter waits for the non-daemon thread to finish; it never will.

**Fix:** Always close SDK contexts in a `finally` block. Never leave them at module scope.

## Reproduction Transcript (ross-scalper.py, 2026-06-28)

### Symptom
Script prints output but the shell prompt never returns. `time python ross-scalper.py` hangs indefinitely.

### Bisection

Adding `print(..., flush=True)` after each step of `main()`:
```
[probe] module loaded in 0.13s USE_LEVEL2=True
[probe] get_account 0.14s status=ACTIVE
2026-06-28 20:38:37,019 ... _init_connect_sync: New connect ready ... quote_ctx
[probe] _init_l2 2.87s ctx=YES
[probe] RossScalper init 0.38s pos=0
[probe] can_trade 0.00s True ok
[probe] entering scan_top_gainers...
[probe] scan_top_gainers done 0.28s -> 0
[HANG]
```

Everything completes normally — but the process never exits.

### Thread Enumeration

```python
import threading
for t in threading.enumerate():
    print(f"  thread: {t.name} daemon={t.daemon}")
```

Output BEFORE closing the Moomoo context:
```
  thread: MainThread daemon=False
  thread: Thread-1 (run) daemon=False
  thread: Thread-2 (_loop) daemon=True
```

Output AFTER explicit `ctx.close()`:
```
  thread: MainThread daemon=False
  thread: Thread-1 (run) daemon=False
  thread: Thread-2 (_loop) daemon=True
[disconnect] Disconnected: conn=0(1) reason=CallClose
[process exits normally]
```

The `_loop` thread (daemon=True, but the wrapper `Thread-1 (run)` is daemon=False) keeps the interpreter alive until the SDK's close path disconnects.

### Fix Applied

```python
def _shutdown_l2():
    """Close Moomoo Level 2 context to release its non-daemon background thread."""
    if _LEVEL2_CTX is not None:
        try:
            close_fn = getattr(_LEVEL2_CTX, "close", None)
            if callable(close_fn):
                close_fn()
        except Exception:
            pass
        globals()["_LEVEL2_CTX"] = None


if __name__ == "__main__":
    try:
        main()
    finally:
        _shutdown_l2()
```

After fix:
- Before: hung for 30s+ (timed out by test)
- After: exits in 2.87s

## Reusable Helper

```python
def _sdk_shutdown(sdk_globals, ctx_name):
    """Generic SDK context closer for cron scripts.

    Use when a script holds an SDK context at module scope. Pass the module's
    globals() and the variable name holding the context.

    Example:
        if __name__ == "__main__":
            try:
                main()
            finally:
                _sdk_shutdown(globals(), "_LEVEL2_CTX")
    """
    ctx = sdk_globals.get(ctx_name)
    if ctx is None:
        return
    try:
        close_fn = getattr(ctx, "close", None)
        if callable(close_fn):
            close_fn()
    except Exception:
        pass
    sdk_globals[ctx_name] = None
```

For scripts holding multiple contexts (e.g., separate quote + trade contexts), call once per context.

## Affected SDKs (Confirmed)

| SDK | Context class | Thread issue | Tested |
|-----|--------------|--------------|--------|
| `moomoo` (moomoo-api) | `OpenQuoteContext` / `OpenSecTradeContext` / `OpenCryptoTradeContext` | Yes — non-daemon `_loop` thread | 2026-06-28 |
| `alpaca_trade_api` legacy | `StreamConn` | Likely (uses push thread) | Not tested |
| `websockets` (sync) | `WebSocketClientProtocol` (held open) | Likely | Not tested |

## Diagnostic Workflow

When a cron job shows `last_status: ok` but you suspect it's hanging:

1. **Run the script standalone** — does the shell prompt return?
2. **Add bisection prints** with `flush=True` — what's the last print?
3. **`threading.enumerate()` after main()** — are there non-daemon threads you didn't spawn?
4. **Check the SDK docs** for `close()` or `disconnect()` methods
5. **Add `try/finally` shutdown** — re-test

## Don't Confuse With SIGTERM

There's a separate (also important) pitfall: SIGTERM handler with `os._exit(0)` for when the cron runner sends a signal mid-execution. See the "SIGTERM Handling" section in `automated-trading-bot` SKILL.md.

Both pitfalls apply to most cron scripts. They solve different problems:
- **SIGTERM handler**: external signal kills the process; cleanup is the OS level
- **SDK context close**: natural main() return; cleanup is application-level

Apply both. Together they cover all exit paths.

## Cron Timeout Masking

The Hermes cron scheduler has a wall-clock timeout that kills hung processes. **This masks the bug** — `last_status: ok` even though nothing useful happened. Always add an explicit termination test if your script imports a long-lived SDK, so future agents catch the regression.

## Reference

- Original bug discovery: 2026-06-28 session
- Test file: `scripts/tests/test_ross_scalper_termination.py`
- Threading docs: <https://docs.python.org/3/library/threading.html>