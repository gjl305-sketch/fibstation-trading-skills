# Dup-Guard Cascading Kill Bug (2026-07-27)

## Symptom
`windows_fib_station_server.py` exits with code 15 (SIGTERM) immediately after startup. Output shows `[dup-guard] killing duplicate ... instance, pid=XXXX` but the server never binds port 5000.

## Root Cause
`_kill_duplicate_instances()` uses `psutil.process_iter()` to find and kill any process whose command line contains `windows_fib_station_server.py`. The bug: Hermes `terminal()` calls spawn bash.exe processes whose command lines ALSO contain the script name (because the command string includes the script path). The dup-guard kills those bash shells, which cascades and kills the child Python server.

Process tree:
```
bash.exe (cmdline contains "windows_fib_station_server.py")  ← dup-guard kills this
  └─ python.exe (the actual server)                           ← dies with exit 15
```

## Reproduction
1. Start Fib Station via `terminal(background=true)` with a command containing the script name
2. Server starts, dup-guard runs at import time
3. Dup-guard finds the parent bash shell (cmdline matches), kills it
4. Child python process receives SIGTERM, exits 15

## Fix
Replace `_kill_duplicate_instances(port)` call (line ~2543) with a simple port bind check:
```python
probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    probe.bind((host, port))
except OSError:
    print(f"[startup] port {port} already in use", file=sys.stderr)
    sys.exit(1)
finally:
    probe.close()
```

## Alternative Launch Methods (if dup-guard must stay)
- VBS wrapper: `WshShell.Run "pythonw.exe script.py", 0, False` — no bash parent
- PowerShell `Start-Process` with `-WindowStyle Hidden` — detached process
- `cmd.exe /C start /min pythonw.exe script.py` — start command detaches

## Key Insight
psutil's `process_iter()` returns ALL processes, including shell wrappers. A cmdline-based match on a script name will always match the parent shell that launched it. Never use cmdline string matching for duplicate detection when the launching context is a shell.

## Files Modified
- `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\scripts\windows_fib_station_server.py` — replaced `_kill_duplicate_instances(port)` call with port bind check
