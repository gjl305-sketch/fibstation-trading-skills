# Daemon Dup-Guard Self-Kill Fix

## Problem
The `trading-event-daemon.py` and `live-data-feed.py` scripts have a `_kill_duplicate_instances()` function that kills other running copies of the same script before starting. However, when launched via Hermes terminal (`python script.py`), the bash wrapper process's command line contains the script name, so the dup-guard sees its own parent process tree and kills itself (SIGTERM/Exit code 15).

## Root Cause
```python
# Old code
for proc in psutil.process_iter(["pid", "cmdline"]):
    if proc.info["pid"] == this_pid:
        continue
    cmdline = proc.info.get("cmdline") or []
    if any(this_script in str(part) for part in cmdline):
        # Kills the bash wrapper that launched us!
```

## Fix Applied
```python
# New code - exclude parent process tree
my_ancestors = set()
try:
    parent = psutil.Process(this_pid).parent()
    while parent:
        my_ancestors.add(parent.pid)
        parent = parent.parent()
except Exception:
    pass

for proc in psutil.process_iter(["pid", "cmdline"]):
    if proc.info["pid"] == this_pid:
        continue
    if proc.info["pid"] in my_ancestors:
        continue  # Skip our parent chain
    cmdline = proc.info.get("cmdline") or []
    if any(this_script in str(part) for part in cmdline):
        proc.kill()
```

## Files Modified
- `C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/trading-event-daemon.py`
- `C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/live-data-feed.py`

## Verification
```bash
# Both daemons now stay running
python trading-event-daemon.py  # Port 5002
python live-data-feed.py        # Port 5003
```

## Lesson
When implementing duplicate process guards for scripts launched via shell wrappers (bash, cmd, PowerShell), always exclude the parent process tree from the kill list. The shell wrapper's cmdline will contain the script name and match the kill criteria.