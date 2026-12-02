# Windows Python vs MSYS Path Syntax

Hermes cron sessions on Windows often run shell commands through bash/git-bash, while Python scripts run under native Windows Python. Those two environments do not use the same path syntax.

## Rule

- Use MSYS-style paths such as `/c/Users/germi/...` for POSIX shell tools (`ls`, `grep`, `pwd`, `bash` commands).
- Use native Windows paths such as `C:/Users/germi/...` or `C:\Users\germi\...` when passing paths to native Windows Python (`pathlib`, `subprocess`, `open()`).

Native Windows Python does not automatically translate `/c/Users/...` into `C:\Users\...`; `pathlib.Path('/c/Users/...')` can be interpreted as a Windows path rooted at `\c\Users\...`, which does not exist.

## Cron Scripting Pattern

When a cron script or verification script needs to resolve Hermes paths on Windows, prefer:

```python
from pathlib import Path

HERMES_SCRIPTS = Path(r"C:\Users\germi\AppData\Local\hermes\scripts")
```

If a path may come from a shell or environment variable, normalize it before using it in Python:

```python
def normalize_windows_path(path: str) -> str:
    if path.startswith("/c/"):
        return "C:" + path[2:]
    if path.startswith("/C/"):
        return "C:" + path[2:]
    return path
```

## Why This Matters for Cron Jobs

Cron jobs often need to locate scripts, logs, `.env` files, and generated artifacts under `C:\Users\<user>\AppData\Local\hermes\...`. A script that works from bash because `ls /c/Users/...` succeeds can still fail when the same string is handed to Python without conversion.

## Practical Check

For verification scripts that read generated logs or summaries, use native paths in Python:

```python
summary = Path(r"C:\Users\germi\AppData\Local\hermes\scripts\logs\loop_20260616.json")
results = json.loads(summary.read_text())
```

This avoids path-resolution failures while still allowing the surrounding shell session to use POSIX-style commands.