# Daemon Memory Pressure Pattern (2026-06-29)

## Symptom
Ruflo daemon log shows:
```
Worker optimize deferred: Memory too low: 2.2% free
Worker consolidate deferred: Memory too low: 3.3% free
```
The daemon stays running (audit worker continues), but optimize and consolidate workers are skipped.

## Root Cause
System disk >90% full. The daemon checks available memory before running memory-intensive workers (optimize loads patterns into RAM, consolidate rebuilds HNSW indices). When free disk is <5%, these workers defer to prevent OOM kills.

## Diagnosis
```bash
# Check disk usage
df -h /c  # or 'wmic logicaldisk get size,freespace,caption' on Windows

# Check daemon log for deferral messages
tail -20 ~/.claude-flow/logs/daemon.log | grep -i "deferred\|memory"

# Check which workers are running
cat ~/.claude-flow/daemon-state.json | python3 -c "import json,sys; d=json.load(sys.stdin); [print(f'{w[\"name\"]}: running={w[\"isRunning\"]}') for w in d.get('workers',[])]"
```

## Fix
Free disk space — workers resume automatically once disk is below ~90%:
```bash
# Windows cleanup
powershell.exe -Command "Get-ChildItem 'C:\Users\germi\AppData\Local\Temp' -Recurse | Remove-Item -Force -Recurse -ErrorAction SilentlyContinue"
pip cache purge
docker system prune -af --volumes
```

## Do NOT
- Restart the daemon (won't help, same disk pressure)
- Edit config to force workers (will OOM)
- Delete daemon-state.json (loses worker progress history)

## Verification
After cleanup, wait 1-2 daemon cycles (5-10 min) and check:
```bash
tail -5 ~/.claude-flow/logs/daemon.log
# Should show "Worker optimize completed" instead of "deferred"
```
