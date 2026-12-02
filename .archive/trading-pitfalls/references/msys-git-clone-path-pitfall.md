# MSYS Git Clone Path Resolution

**Added 2026-07-20.** git clone reports success but directory invisible to MSYS ls/cd/find.

## Symptom
```bash
git clone https://github.com/user/repo.git /c/Users/germi/path/repo
# Output: "Cloning into '...' done."
ls /c/Users/germi/path/repo/
# Output: "No such file or directory"
```

## Root Cause
MSYS path translation fails silently for some Windows-native paths. The directory exists on the Windows filesystem but MSYS can't see it.

## Fix
Use Python subprocess with Windows-native paths:
```python
import subprocess, os
target = r'C:\Users\germi\path\repo'
result = subprocess.run(['git', 'clone', url, target], capture_output=True, text=True)
print(os.path.exists(target))  # True — directory exists
print(os.listdir(target)[:5])  # Shows files
```

## Verification
```python
python -c "import os; print(os.path.exists(r'C:\Users\germi\path\repo'))"
# True = directory exists (even if MSYS ls shows nothing)
```

## Prevention
Always use Python subprocess with `r'C:\Users\...'` paths for git operations on Windows/MSYS.
Never rely on MSYS `ls`/`cd` to verify git clone results.
