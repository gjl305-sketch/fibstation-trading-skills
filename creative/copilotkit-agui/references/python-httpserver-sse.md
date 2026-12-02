# Python HTTPServer + CopilotKit AG-UI SSE Integration

When you cannot use a full backend framework (Next.js, Express, etc.) but need AG-UI's event-streaming to a frontend, integrate directly into Python's `http.server.HTTPServer` + `BaseHTTPRequestHandler`.

## Architecture

```
Frontend (EventSource)  ←SSE←  Python HTTPServer (/api/events)
      ↑                              ↓
      └──── POST /api/agent-event ───┘   ← agent state updates from Hermes/cron
```

## SSE Endpoint Implementation

```python
import json, threading
from http.server import HTTPServer, BaseHTTPRequestHandler

SSE_CLIENTS = []  # list of (wfile, lock) tuples

def broadcast_event(event):
    """Push a CopilotKit AG-UI event to all connected SSE clients."""
    payload = f"data: {json.dumps(event)}\n\n"
    dead = []
    for wfile, lock in SSE_CLIENTS:
        try:
            with lock:
                wfile.write(payload.encode())
                wfile.flush()
        except Exception:
            dead.append((wfile, lock))
    for d in dead:
        try:
            SSE_CLIENTS.remove(d)
        except ValueError:
            pass

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        if self.path == "/api/events":
            return self._sse_events()
        # ... other handlers ...

    def do_POST(self):
        if self.path == "/api/agent-event":
            return self._receive_event()
        # ... other handlers ...

    def _sse_events(self):
        """CopilotKit AG-UI SSE stream."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()

        lock = threading.Lock()
        SSE_CLIENTS.append((self.wfile, lock))

        # Send initial state snapshot
        initial = {
            "type": "STATE_SNAPSHOT",
            "agents": AGENT_STATE,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.wfile.write(f"data: {json.dumps(initial)}\n\n".encode())
        self.wfile.flush()

        # Keep-alive ping every 30s
        keepalive_stop = threading.Event()
        def ping():
            while not keepalive_stop.is_set():
                keepalive_stop.wait(30)
                if keepalive_stop.is_set():
                    break
                try:
                    with lock:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                except Exception:
                    break
        t = threading.Thread(target=ping, daemon=True)
        t.start()

        # Block until client disconnects
        try:
            while True:
                if not self.rfile.read(1):
                    break
        except Exception:
            pass
        finally:
            keepalive_stop.set()
            try:
                SSE_CLIENTS.remove((self.wfile, lock))
            except ValueError:
                pass

    def _receive_event(self):
        """Receive agent state updates from Hermes/cron and broadcast."""
        try:
            body = json.loads(self.rfile.read(
                int(self.headers.get("Content-Length", 0))))
            ev_type = body.get("type", "")
            if ev_type == "AGENT_STATE_UPDATE":
                name = body.get("agent", "")
                if name in AGENT_STATE:
                    AGENT_STATE[name].update(body.get("state", {}))
                elif name:
                    AGENT_STATE[name] = body.get("state", {})
                broadcast_event({
                    "type": "STATE_DELTA",
                    "agent": name,
                    "state": AGENT_STATE.get(name, {}),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
            self._json({"received": True})
        except Exception as e:
            self._json({"error": str(e)}, 500)
```

## Frontend Client

```javascript
// Browser-side EventSource consumer for the AG-UI SSE stream
(function(){
  const evtSource = new EventSource('/api/events');

  evtSource.onopen = () => {
    console.log('[AG-UI] SSE stream connected');
  };

  evtSource.onmessage = (e) => {
    try {
      const event = JSON.parse(e.data);
      if (event.type === 'STATE_SNAPSHOT') {
        // Initial state: render all agents
        renderAgents(event.agents);
      } else if (event.type === 'STATE_DELTA') {
        // Incremental update: patch one agent's state
        updateAgent(event.agent, event.state);
      }
    } catch (err) {
      console.error('[AG-UI] Parse error:', err);
    }
  };

  evtSource.onerror = () => {
    console.warn('[AG-UI] Connection lost, retrying...');
  };
})();
```

## Known Pitfalls

- **Python's `http.server` is single-threaded.** The `_sse_events()` blocks on a read loop per client. Multiple SSE clients will be serialized. For >5 concurrent clients, switch to a threaded server (`ThreadingHTTPServer`).
- **MSYS bash on Windows:** Running HTTP servers as background processes via Hermes terminal can produce empty `wfile.write()` responses due to MSYS socket lifecycle interaction. The same server works correctly when launched from PowerShell, desktop `.bat`, or Task Scheduler.
- **Keep-alive pings are essential.** Without them, many proxies and CDNs close idle SSE connections after 60-120s.
- **`X-Accel-Buffering: no`** prevents nginx from buffering the SSE stream. Required if a reverse proxy sits in front.