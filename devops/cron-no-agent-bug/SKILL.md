---
name: cron-no-agent-bug
description: no_agent cron jobs produce empty stdout on Windows — workaround and fix
tags: [cron, scheduler, windows, bug, no_agent]
---

# Cron `no_agent` Script Runner Bug (Windows)

## Symptom
`no_agent: true` cron jobs that run Python scripts produce "empty stdout — silent run" even though the scripts work fine when run manually. No errors in logs.

## Root Cause
The scheduler's `_run_job_script()` in `cron/scheduler.py` uses `sys.executable` (the hermes venv Python) and `subprocess.run()` with `capture_output=True`. On Windows, the subprocess may not capture stdout correctly from certain Python scripts — likely an encoding or pipe buffering issue specific to the hermes gateway process.

The function correctly sets `cwd=str(path.parent)` (scripts dir) and the script path resolves fine. The issue is in the stdout capture, not path resolution.

## Workaround
Switch the cron job from `no_agent: true` to agent mode:
1. Clear the `script` field: `cronjob update <id> script=""`
2. Clear the `workdir` field: `cronjob update <id> workdir=""`
3. Set a prompt that tells the agent to run the script via terminal tool:
   ```
   Run the script and deliver results. Execute:
   python C:\Users\germi\AppData\Local\hermes\scripts\<script>.py
   If output is empty, respond [SILENT]. Otherwise output the results directly.
   ```

This uses the agent's terminal tool (which works) instead of the scheduler's subprocess runner.

## Cost Trade-off
Agent mode costs ~1 API call per tick (model + tokens). For high-frequency jobs (every 1-5 min), this adds up. Consider:
- Using a larger interval (e.g., `*/15` instead of `*/5`)
- Combining multiple checks into one script
- Keeping `no_agent` for scripts that definitely work (bash scripts seem fine)

## Affected Jobs (as of 2026-06-06)
- `fast-crypto-scanner` — switched to agent mode ✓
- `crypto-movers-24-7` — switched to agent mode ✓
- `crypto-trading-bot-scanner` — switched to agent mode ✓
- `crypto-stop-monitor-1min` — switched to agent mode ✓
- Stock scanners (fast-peak, fast-active, fast-quiet, market-gapper) — still `no_agent`, haven't been tested recently. Fix if they break on Monday.

## Prevention
When creating new `no_agent` cron jobs on Windows, test them first with `cronjob run` and verify the output file is non-empty (check `wc -c` on the output file). If empty, switch to agent mode immediately.
