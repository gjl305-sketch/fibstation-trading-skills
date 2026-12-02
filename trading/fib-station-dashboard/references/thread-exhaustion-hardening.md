# Thread-exhaustion hardening for long-lived Python servers

Mechanism: a Windows `ThreadingHTTPServer` plus websockets sync clients can
wedge the whole process when bad peers pile up threads. Symptoms:
- threaddump count balloons (`grep -c '^Thread 0x' <threaddump>`) from ~40 to 150-200+
- many stacks in `websockets .../sync/connection.py` keepalive -> join()
- several stacks in `socketserver.py process_request_thread` / `Thread.start()`
- `/api/health` (15s timeout) fails even though the handler is cheap
- a supervisor whose health check hits that endpoint reads "wedged" -> kill-loop -> park

Fix the two unbounded pools:

## 1. Outbound websockets sync client connector
Library defaults leave a keepalive thread blocked in `join()` for
`ping_timeout + close_timeout` after a dead peer. Tighten:

```python
def _default_connector(uri, *, headers, open_timeout):
    from websockets.sync.client import connect
    return connect(
        uri,
        additional_headers=dict(headers),
        open_timeout=open_timeout,
        ping_interval=15.0,
        ping_timeout=5.0,
        close_timeout=3.0,
    )
```

A session that survives is unaffected; a dead peer is dropped in one 15s cycle.

## 2. ThreadingHTTPServer concurrency cap

```python
class FibStationHTTPServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True
    MAX_CONCURRENT_REQUESTS = 96

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._request_slots = threading.BoundedSemaphore(self.MAX_CONCURRENT_REQUESTS)

    def process_request(self, request, client_address):
        if not self._request_slots.acquire(blocking=False):
            try:
                request.shutdown(socket.SHUT_RDWR)
                request.close()
            except Exception:
                pass
            self.log_message("Rejected %s: concurrent request cap reached", client_address)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._request_slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._request_slots.release()
```

A refused request is retried by the frontend on its next poll; a wedged process
is not recoverable without a kill, so refusing is strictly better.

## Verification
- Count threads before/after: `grep -c '^Thread 0x' <threaddump>`. Healthy ~40;
  the fatal wedge was 197 with 9 blocked in `Thread.start()`.
- Watch the supervisor log for `[wedged]` vs `[ok]` over several cycles.
- An accept-side connection guard (rate-breaker + semaphore) bounds inbound WS
  storms; the two fixes above close the outbound WS and HTTP request paths that
  the accept guard cannot see.
