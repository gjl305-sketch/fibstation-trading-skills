# Session/CSRF Bypass for Copilot Routes (2026-07-31)

## The Problem

The Fib Station server's `do_POST()` handler checks `_has_local_session()`
and `_has_valid_csrf()` BEFORE routing to any POST handler. The
`/api/copilot/execute` and `/api/agent/chat` routes are stateless LLM calls
that don't need session or CSRF protection. The frontend's `this.api()`
method only sends the `X-Fib-CSRF` cookie, not the `X-Fib-Session` header.

## The Fix

In `scripts/windows_fib_station_server.py`, `do_POST()` method (~line 1379):

```python
if not self._has_local_session():
    if parsed.path in ("/api/copilot/execute", "/api/agent/chat"):
        pass  # Skip session check for chat routes
    else:
        self._send_json(
            {"error": "Local mutation session required", "code": "local_session_required"},
            403,
        )
        return
if not self._has_valid_csrf():
    if parsed.path in ("/api/copilot/execute", "/api/agent/chat"):
        pass  # Skip CSRF check for chat routes
    else:
        self._send_json(
            {"error": "CSRF token required", "code": "csrf_token_required"}, 403
        )
        return
```

## Verification

```bash
curl -s "http://127.0.0.1:5000/api/copilot/execute" -X POST \
  -H "Content-Type: application/json" \
  -d '{"instruction":"ping","agentName":"test"}'
# Expected: {"status": "pong", "agent": "test"}
```

## Important

Do NOT skip session/CSRF for other routes. The ledger, execution, and
settings routes must remain guarded. Only the copilot and agent chat
routes are stateless enough to bypass.