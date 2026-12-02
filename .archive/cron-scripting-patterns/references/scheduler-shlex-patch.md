# Scheduler shlex.split() Patch

**File:** `cron/scheduler.py` in `~/.hermes/hermes-agent/` or `~/AppData/Local/hermes/hermes-agent/`

## Problem

`_run_job_script(script_path)` does `Path(script_path)` on the full string including arguments. `"scanner.py --tier peak"` becomes a filename lookup for `scanner.py --tier peak` → "Script not found".

## Patch (3 hunks)

### 1. Import shlex (after `import shutil`)

```python
import shutil
import shlex    # ← add this
import subprocess
```

### 2. Split script path from arguments (line ~882)

```python
# Before:
raw = Path(script_path).expanduser()

# After:
parts = shlex.split(script_path)
raw = Path(parts[0]).expanduser()
```

### 3. Pass arguments to subprocess (line ~925)

```python
# Before:
argv = [_bash, str(path)]
# ...
argv = [sys.executable, str(path)]

# After:
argv = [_bash, str(path)] + parts[1:]
# ...
argv = [sys.executable, str(path)] + parts[1:]
```

## Verification

After patching, test by creating a cron job with arguments in the script field:

```bash
# Should now work (previously failed with "Script not found")
hermes cron create "*/5 * * * *" --script "fast-market-scanner.py --tier peak" --no-agent
```

## Status

- **Applied locally:** 2026-05-31
- **Upstream:** Not yet merged (hermes-agent cron/scheduler.py)
- **Workaround:** Use thin wrapper scripts that call the main script with correct args
