# World Monitor Windows Installation Pitfall

**Added 2026-07-20.** npm install hangs on large projects; MSYS path issues with OneDrive.

## Symptom

1. `git clone` reports "done" but `ls` shows nothing
2. `npm install` hangs for 5+ minutes on large projects (4000+ files)

## Root Cause

1. MSYS path translation fails silently for OneDrive paths
2. npm install on Windows with large node_modules trees can be extremely slow

## Fix

1. Clone to non-OneDrive path: `C:\Users\germi\AppData\Local\hermes\projects\worldmonitor`
2. Use Python subprocess for npm install (more reliable than MSYS bash):

```python
import subprocess, os
os.chdir(r'C:\Users\germi\AppData\Local\hermes\projects\worldmonitor')
result = subprocess.run(['npm', 'install'], capture_output=True, text=True, timeout=300)
print(result.stdout[-500:] if result.stdout else '')
print(result.stderr[-500:] if result.stderr else '')
```

3. Verify with: `ls node_modules/.package-lock.json`

## Verification

```bash
cd /c/Users/germi/AppData/Local/hermes/projects/worldmonitor
ls node_modules/.package-lock.json && echo "Install complete"
```
