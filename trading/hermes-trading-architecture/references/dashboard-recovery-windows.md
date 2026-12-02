# Dashboard v3 Recovery — Windows Zombie Connections

## Symptom
Dashboard runs on port 8767 (`netstat` shows LISTENING) but `curl http://127.0.0.1:8767/api/health` times out. No error in process output.

## Root Cause
Python's `http.server.HTTPServer` does not properly handle CLOSE_WAIT sockets. When multiple clients (dashboard browser tabs, cron health checks, headroom) connect concurrently and leave connections in CLOSE_WAIT, the single-threaded server becomes unresponsive.

## Diagnosis
```bash
# Check for zombie connections
netstat -ano | grep 8767

# Look for CLOSE_WAIT sockets and stale LISTENING PIDs
# Multiple PIDs may show LISTENING — zombies from crashed instances
```

## Recovery Steps

### 1. Find stale PIDs
```bash
netstat -ano | grep ':8767 ' | grep LISTENING
```
Output shows PIDs binding port 8767 (e.g., `LISTENING 5964`, `LISTENING 14012`).

### 2. Kill all stale PIDs
```bash
# MSYS double-slash syntax is REQUIRED — single-slash interprets as file path
taskkill //F //PID <pid1> //PID <pid2>
```
Repeat until `netstat -ano | grep ':8767 ' | grep LISTENING` returns nothing. You may need 2-3 rounds if the Task Scheduler respawns processes.

### 3. Wait for port to fully release
```bash
sleep 3 && netstat -ano | grep ':8767 ' | grep LISTENING
# Expected: empty — port free
```

### 4. Restart clean
```bash
cd /c/Users/germi/AppData/Local/hermes/scripts
# Start via background terminal:
# terminal(background=true, command="/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe dashboard-server.py 8767")
```

### 5. Verify
```bash
curl -s --max-time 3 http://127.0.0.1:8767/api/health
# Expected: {"status": "ok", "port": 8767, "alpaca": true, "moomoo_python": true}
```

## Prevention
- Avoid hammering dashboard with rapid concurrent API calls from multiple sources
- Consider wrapping the HTTPServer with threading for concurrent connection handling
- Add a healthcheck cron that restarts the dashboard if health endpoint times out