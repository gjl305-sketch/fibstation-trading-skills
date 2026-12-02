# Cron runner may resolve scripts from a stale shadow directory even when workdir is correct

## Symptom

A cron job's `workdir` points to `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\scripts`
(the live dir), `script` field names a file that **does** exist there, but the
job still fails with a traceback referencing the **old** path:

```
File "C:\Users\germi\AppData\Local\hermes\scripts\performance-review.py", line 62
```

## Root cause (2026-08-06 — verified)

The Hermes cron scheduler resolves the `script` field against `workdir`, but
the **runner subprocess** can still resolve Python modules or `__file__` paths
via the interpreter's `sys.path` or `PYTHONPATH` which may include the old
`APPDATA\Local\hermes\scripts` directory. The old directory contains **stale
copies** of scripts that predate patches applied to the Desktop tree.

This was confirmed in practice (2026-08-06):
- `workdir` in `jobs.json` → Desktop overhaul `scripts/`
- Script exists at both paths
- Cron runner error traceback referenced `AppData\Local\hermes\scripts\performance-review.py` (stale, unpatched copy)

## Fix (2026-08-06 — verified via force-run)

**Symlink the old directory to the new one** so there is only one source of
truth:

```python
import os, shutil

old_dir = r'C:\Users\germi\AppData\Local\hermes\scripts'
new_dir = r'C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\scripts'

# 1. Back up the stale old dir
backup = old_dir + '.bak-20260806-stale'
if os.path.exists(backup):
    shutil.rmtree(backup)
os.rename(old_dir, backup)

# 2. Symlink old -> new so any path resolution hits the live tree
os.symlink(new_dir, old_dir, target_is_directory=True)
```

After this, any cron runner resolution against the old `hermes\scripts`
path transparently lands in the Desktop overhaul directory.

**Alternative (less elegant):** Manually `shutil.copy2` every patched script
to the old dir. Fragile — future edits will drift again.

## Prevention

- After any script patch, check if the old `hermes\scripts` dir exists and
  contains stale copies:
  ```python
  import os
  old = r'C:\Users\germi\AppData\Local\hermes\scripts'
  if os.path.isdir(old) and not os.path.islink(old):
      print("WARNING: old hermes/scripts is a real dir, not a symlink — stale copies may shadow patches")
  ```
- Treat `hermes\scripts` as a **potential shadow copy** of the real scripts dir.
  Always verify via the traceback path or `cron/executions.db.error` when a
  fix doesn't take effect after a patch.

## Related

- `cron-workdir-retarget-2026-08-05.md` — the original migration that emptied hermes/scripts
- `hermes-scripts-audit` skill — periodic duplicate detection
