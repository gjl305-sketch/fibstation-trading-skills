# Python Zombie Process & Port Recovery Pattern (2026-07-14)

## Problem

Iterating on long-lived Python HTTP servers (dashboard-server, fib_station, backtest-server) leaves **orphaned LISTENING sockets** and **stale bytecode** causing:

1. **Port in use** — new server fails to bind, dies silently, old zombie keeps serving STALE code
2. **Stale code execution** — `__pycache__/` serves old `.pyc` even after source edit
3. **MSYS `taskkill /F /PID` fails** — bash interprets `/F` as path `C:/Program Files/...`

## Symptoms

- Edit server file → restart → behavior doesn't change
- `curl http://localhost:PORT` returns old HTML / old API responses
- `netstat -ano | grep :PORT` shows MULTIPLE LISTENING entries
- `python -c "import module"` loads from `__pycache__/` not edited source

## Recovery Procedure (Windows/MSYS)

### 1. Find ALL PIDs on the port

```bash
netstat -ano | grep ":PORT " | grep LISTENING
# Example: netstat -ano | grep ":8767 " | grep LISTENING
```

### 2. Kill ALL via PowerShell (NOT MSYS taskkill)

```bash
powershell.exe -Command "Stop-Process -Id <pid1>,<pid2>,<pid3> -Force"
# Example: powershell.exe -Command "Stop-Process -Id 1234,5678 -Force"
```

### 3. Verify port fully released

```bash
netstat -ano | grep ":PORT " | grep LISTENING
# Should return EMPTY
```

### 4. Clear Python bytecode cache

```bash
rm -rf /c/Users/germi/AppData/Local/hermes/scripts/__pycache__/
# Or for any script location:
find /c/Users/germi -name "__pycache__" -path "*scripts*" -exec rm -rf {} + 2>/dev/null
```

### 5. Start fresh with `-B` flag (no bytecode write)

```bash
python -B dashboard-server.py 8767
# Or for production (still clears cache first):
rm -rf __pycache__ && python dashboard-server.py 8767
```

## Prevention Protocol

### For Development
- Always use `python -B` to skip `.pyc` writes
- Clear `__pycache__/` before every restart
- Use `terminal(background=true)` for tracking, not raw `nohup &`

### For 24/7 Production
- Use `.bat` wrapper + Task Scheduler (Logon trigger)
- Wrapper uses `pythonw -u` (unbuffered, no console)
- Process supervision outside Hermes session

### Critical HTTP Protocol Rule

**NEVER** call `send_header()` before `send_response()` in `BaseHTTPRequestHandler`:

```python
# WRONG — causes BadStatusLine on Windows
def do_GET(self):
    self._cors()          # calls send_header() 
    self._json(data)      # send_response() too late

# CORRECT — inline headers AFTER status
def do_GET(self):
    try:
        return self._json(some_data)
    except Exception as e:
        return self._json({"error": str(e)}, 500)

def _json(self, data, status=200):
    self.send_response(status)     # ALWAYS FIRST
    self.send_header("Access-Control-Allow-Origin", "*")
    self.send_header("Content-Type", "application/json")
    self.end_headers()
    self.wfile.write(json.dumps(data).encode())
```

## Verification Checklist (Post-Recovery)

- [ ] `netstat -ano | grep :PORT` = exactly 1 LISTENING entry
- [ ] `curl -v http://localhost:PORT/api/health` returns JSON with correct status
- [ ] `curl -s http://localhost:PORT/ | grep -c "<x-dc>"` = 1 (DC HTML)
- [ ] Edit a response string in server, restart, verify change appears
- [ ] No `__pycache__/` next to server file

## Related References

- `references/dashboard-server-launch-pattern.md` — full launch procedure
- `references/dc-dashboard-deployment.md` — DC deployment on Windows