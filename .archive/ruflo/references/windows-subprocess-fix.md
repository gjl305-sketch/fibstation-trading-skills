# Windows Subprocess Pipe Inheritance Fix

## Problem

Spawning a Node.js MCP server (like Ruflo) as a subprocess from Python on Windows
fails because the `npx.CMD` wrapper does not properly inherit stdin/stdout/stderr
pipes. Symptoms:
- `select.select()` on `process.stdout` returns empty (Windows `select` only works
  on sockets, not pipes)
- `_read_response()` returns `None` → "initialize failed: None"
- Ruflo MCP reports `Starting in stdio mode` but never responds to JSON-RPC

## Root Cause

Two issues combine:

1. **npx.CMD wrapper breaks pipe inheritance**: `subprocess.Popen(['npx', ...])`
   resolves `npx` to `npx.CMD` via PATHEXT. The `.CMD` wrapper spawns `node.exe`
   as a child that does NOT inherit the parent's stdin/stdout/stderr handles.

2. **select.select() on pipes is a no-op on Windows**: Only socket FDs are
   selectable. `select.select([process.stdout], [], [], t)` always returns empty.

## Fix

### 1. Use node.exe directly instead of npx

Call `node.exe` with the `ruflo/bin/ruflo.js` script path — bypasses `.CMD`
wrapper so pipes are inherited directly.

```python
node_exe = "C:\\Program Files\\nodejs\\node.exe"
if not os.path.exists(node_exe):
    node_exe = "C:\\Program Files (x86)\\nodejs\\node.exe"
if not os.path.exists(node_exe):
    node_exe = "node"  # fall back to PATH

ruflo_js = os.path.expandvars(
    "%APPDATA%\\npm\\node_modules\\ruflo\\bin\\ruflo.js"
)
if not os.path.exists(ruflo_js):
    ruflo_js = "/c/Users/germi/AppData/Roaming/npm/node_modules/ruflo/bin/ruflo.js"

cmd_args = [node_exe, ruflo_js] + args[2:]  # skip npx, -y
```

### 2. Use STARTUPINFO to hide window

```python
startupinfo = subprocess.STARTUPINFO()
startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
startupinfo.wShowWindow = 0  # SW_HIDE

proc = subprocess.Popen(
    cmd_args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, env={**os.environ}, startupinfo=startupinfo,
)
```

### 3. Queue-based reader (replaces select.select)

```python
import queue

# __init__:
self._read_queue = queue.Queue()

# start():
threading.Thread(target=self._read_loop, daemon=True).start()

# _read_loop:
def _read_loop(self):
    while self.process and not self.process.poll():
        line = self.process.stdout.readline()
        if not line: break
        self._read_queue.put(line)

# _read_line (replaces select.select):
def _read_line(self, timeout=5.0):
    try:
        return self._read_queue.get(timeout=timeout)
    except queue.Empty:
        return None
```

## Verification

```bash
python scripts/windows_fib_station_server.py
# Logs: [ruflo-mcp] 327 tools loaded, 327 tools available
curl -X POST http://127.0.0.1:5000/mcp/messages \
  -d '{"jsonrpc":"2.0","id":"1","method":"tools/list","params":{}}'
# Returns 348 tools (21 broker + 327 Ruflo)
```

## Applied In

`scripts/windows_fib_station_server.py` — RufloMcpClient.start(),
_read_line(), _read_response(), _read_loop().

## Applies To

Any Python spawning `npx`/`*.CMD` subprocesses on Windows needing
bidirectional pipe communication.