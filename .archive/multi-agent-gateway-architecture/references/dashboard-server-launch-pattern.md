# Dashboard Server Launch Pattern (Windows/MSYS) — Verified 2026-07-14

## Port Argument Trap

The dashboard-server.py (and fibo_dashboard_server.py, windows_fib_station_server.py) expect a **positional port argument**, NOT `--port`:

```bash
# CORRECT
python3 dashboard-server.py 8767

# WRONG — --port is ignored, defaults to 8770
python3 dashboard-server.py --port 8767
```

**Verification:** `grep -n "port" dashboard-server.py | head -5` should show positional parsing.

## Launch Approaches

### Approach A: Session-Scoped (Hermes-Native, Recommended for Testing)

```bash
# From Hermes terminal tool
terminal(
  command="cd /c/Users/germi/AppData/Local/hermes/scripts && python3 dashboard-server.py 8767",
  background=true,
  timeout=600,
  notify_on_complete=true
)

# Verify
process action=list
curl -v http://127.0.0.1:8767/
```

**Note:** Background processes receive SIGTERM when Hermes session ends. For 24/7, use Approach B.

### Approach B: 24/7 Persistence (Session-Independent)

```bash
cd /c/Users/germi/AppData/Local/hermes/scripts
nohup python3 dashboard-server.py 8767 > /tmp/dashboard.log 2>&1 &

# Verify
curl -v http://127.0.0.1:8767/
```

For true 24/7 on Windows: create `.bat` wrapper + register with Task Scheduler (Logon trigger, NOT Boot trigger).

### Approach C: Windows Task Scheduler (Production)

```powershell
# Register-ScheduledTask.ps1
$action = New-ScheduledTaskAction -Execute "C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\pythonw.exe" -Argument "-u C:\Users\germi\AppData\Local\hermes\scripts\dashboard-server.py 8767"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "germi" -Delay "00:00:30"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 0) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName "Hermes_Dashboard" -Action $action -Trigger $trigger -Settings $settings -Force
```

**Key:** Use `pythonw` (not `python`) for no console window. Use `-u` for unbuffered output.

## Pre-Launch Checklist

```bash
# 1. Port free?
netstat -ano | grep ":8767 " | grep LISTENING
# If LISTENING → kill via PowerShell (see python-zombie-process-pattern.md)

# 2. Python available?
python3 --version
# Or venv:
/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe --version

# 3. Script exists?
ls -la /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py
```

## Post-Launch Verification

```bash
# Health check
curl -s http://127.0.0.1:8767/api/health | python -m json.tool
# Expect: {"status":"ok","alpaca":true,"moomoo_python":true}

# DC HTML
curl -s http://127.0.0.1:8767/ | grep -c "<x-dc>" | wc -l
# Expect: 1

# Support files
curl -s http://127.0.0.1:8767/support.js | head -1
# Expect: JavaScript (not 404)
curl -s http://127.0.0.1:8767/image-slot.js | head -1
# Expect: JavaScript (not 404)

# Agents API
curl -s http://127.0.0.1:8767/api/hermes/agents | python -c "import json,sys; a=json.load(sys.stdin); print(f'{len(a)} agents')"
```

## Common Failure Modes

| Symptom | Cause | Fix |
|---------|-------|-----|
| `BadStatusLine: Access-Control-Allow-Origin: *` | `send_header()` before `send_response()` | Inline CORS AFTER `send_response()` |
| Port in use but no process | Zombie socket | `netstat -ano` → PowerShell kill all PIDs |
| Browser loads, curl fails | HTTP/0.9 quirk | Browser works; curl rejects — not a server bug |
| `__pycache__` serves old code | Bytecode cache | `rm -rf __pycache__` + `python -B` |
| DC HTML empty | Missing `support.js` or `image-slot.js` | Copy all 3 files to serve dir |

## TDD Test Pattern (Before Production Deploy)

```python
class TestFiboDashboardServer(unittest.TestCase):
    PORT = 18767  # Test port

    @classmethod
    def setUpClass(cls):
        from fibo_dashboard_server import Handler
        cls._httpd = HTTPServer(("127.0.0.1", cls.PORT), Handler)
        cls._thread = threading.Thread(target=cls._httpd.serve_forever, daemon=True)
        cls._thread.start()
        time.sleep(0.5)

    def _get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.PORT)
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, resp.read().decode()

    def test_serves_dc_html(self):
        status, data = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("FIBOAGENT", data)  # Unique to this DC

    def test_health_endpoint(self):
        status, data = self._get("/api/hermes/health")
        self.assertEqual(status, 200)
        self.assertIn("status", data)

    def test_support_js(self):
        status, _ = self._get("/support.js")
        self.assertEqual(status, 200)
```

## Related References

- `references/python-zombie-process-pattern.md` — zombie recovery
- `references/dc-dashboard-deployment-2026-07-06.md` — DC deployment details
- `references/fib-station-openrouter-hermes-wiring.md` — OpenRouter key sync