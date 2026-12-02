# TDD Debugging Patterns for Trading Scripts

Patterns discovered while applying test-driven development to trading system
optimization bugs (2026-06-28 session).

## Pattern 1: RED→GREEN for Data Pipeline Bugs

When a script produces wrong output (not a crash), write a test that:
1. Loads the real data file (trade_outcomes.json)
2. Calls the analysis function in isolation via importlib
3. Asserts the output has the expected structure

**Example** — day-of-week extraction bug:
```python
# RED test: assert "unknown" NOT in day_performance keys
probe = """
import sys, json, importlib.util
sys.path.insert(0, r'C:\\Users\\germi\\AppData\\Local\\hermes\\scripts')
spec = importlib.util.spec_from_file_location('opt_mod',
    r'C:\\Users\\germi\\AppData\\Local\\hermes\\scripts\\scanner-auto-optimizer.py')
opt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(opt)
with open(r'C:\\Users\\germi\\AppData\\Local\\hermes\\scripts\\trade_outcomes.json') as f:
    data = json.load(f)
trades = data['trades'] if isinstance(data, dict) else data
analysis = opt.analyze_patterns(trades)
print('DAY_PERF_JSON=' + json.dumps(analysis.get('day_performance', {})))
"""
```

Run via `subprocess.run([VENV_PY, "-u", "-c", probe], ...)` and parse stdout.

## Pattern 2: Import Modules with Hyphens

Python files with hyphens (`ross-scalper.py`, `scanner-auto-optimizer.py`) cannot be
imported directly. Use `importlib.util.spec_from_file_location`:

```python
import importlib.util
spec = importlib.util.spec_from_file_location("module_name", "path/to/file.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
# Now access: mod.MIN_GAP_PCT, mod.analyze_patterns(), etc.
```

## Pattern 3: Bisecting a Hanging Script

When a script hangs with zero output:
1. Replicate `main()` step-by-step with timing prints
2. Use `-u` flag for unbuffered output
3. Run with short timeout (5-8s)
4. The step that doesn't print its timing line is the hang point

```python
t0 = time.time()
step1 = mod.function1()
print(f"function1: {time.time()-t0:.2f}s", flush=True)

t1 = time.time()
step2 = mod.function2()
print(f"function2: {time.time()-t1:.2f}s", flush=True)
# ... continue until timeout
```

## Pattern 4: unittest -v Output Goes to STDERR

When running `python -m unittest module -v` via subprocess, the per-test results
("... ok", "Ran N tests", "OK") go to **stderr**, not stdout. Always check both:

```python
r = subprocess.run([VENV_PY, "-m", "unittest", "module", "-v"],
                   stdout=PIPE, stderr=PIPE, text=True)
combined = (r.stdout or "") + (r.stderr or "")
passed = r.returncode == 0 and "OK" in combined and "... ok" in combined
```

## Pattern 5: subprocess.run capture_output May Be Empty on Windows

On Windows with certain Python builds, `capture_output=True` can return empty
stdout/stderr for unittest runs. Use explicit `stdout=PIPE, stderr=PIPE` instead,
or use `Popen` with `communicate()`:

```python
p = Popen([VENV_PY, "-m", "unittest", ...], stdout=PIPE, stderr=PIPE, text=True)
out, err = p.communicate(timeout=60)
```

## Pattern 6: TDD for Cron Scripts

Cron scripts run via `python script.py` (not as modules). Test them the same way:
```python
r = subprocess.run([VENV_PY, "-u", "path/to/script.py"],
                   capture_output=True, text=True, timeout=30,
                   cwd=scripts_dir)
assert r.returncode == 0
assert "expected_output" in r.stdout
```

For hang detection, use a tight timeout (30s) and assert the script completes within budget.
