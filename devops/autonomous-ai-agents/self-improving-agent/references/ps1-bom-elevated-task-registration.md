# PS 5.1 UTF-8 BOM Trap + Elevated Task Registration (2026-08-09)

Two Windows/PowerShell lessons from registering the 3 per-desk Fib Station cron tasks.

## 1. PS 5.1 UTF-8 BOM trap — "The string is missing the terminator"

**Symptom:** A `.ps1` that renders fine in an editor fails to parse in Windows
PowerShell 5.1 with `The string is missing the terminator: "` at a later,
unrelated line, plus `Missing closing '}' in statement block`.

**Root cause:** The file was saved as UTF-8 **without BOM**. Windows PowerShell
5.1 reads BOM-less scripts as ANSI/cp1252. A UTF-8 em-dash (E2 80 94) becomes
three cp1252 characters whose last byte (0x94) decodes as a right smart-quote
(U+201D). PowerShell normalizes smart quotes to ASCII `"`, which closes the
enclosing string early. The next real `"` then starts an unclosed string →
parser error at the END of the string, not where the problem actually is.

Consequence in practice: the whole script fails to parse, so EVERY desk
registration failed even though the ASCII quote counts were perfectly balanced
(`grep` and `awk` showed even counts — the smart-quote wasn't visible as `"`).

**Detection:**
```bash
head -c3 yourscript.ps1 | xxd        # must start with efbbbf ; missing BOM = small issue here
grep -nP '[^\x00-\x7F]' yourscript.ps1   # non-ASCII present → BOM REQUIRED
```
PowerShell parser check (authoritative):
```powershell
$e = $null
[System.Management.Automation.Language.Parser]::ParseFile('C:\path\file.ps1', [ref]$null, [ref]$e)
if ($e.Count -eq 0) { 'PARSE OK' } else { $e | ForEach-Object { $_.Message } }
```

**Fix:** prepend a UTF-8 BOM:
```bash
printf '\xef\xbb\xbf' > _tmp && cat yourscript.ps1 >> _tmp && mv _tmp yourscript.ps1
```

**Rule:** any `.ps1` containing non-ASCII (em-dashes `—`, curly quotes, en-dashes)
MUST have a UTF-8 BOM. PowerShell 7/Core handles BOM-less UTF-8 correctly; 5.1 does not.

## 2. Elevated Register-ScheduledTask from a non-elevated shell

`Register-ScheduledTask -RunLevel Highest` throws "Access is denied" from a
normal MSYS bash session. Elevate the entire registration in ONE UAC prompt:

```powershell
Start-Process -FilePath powershell -Verb RunAs -Wait -ArgumentList `
  '-NoProfile','-ExecutionPolicy','Bypass','-File','C:\path\to\register-all.ps1'
```
- `-Wait` blocks until the elevated child finishes.
- Have the elevated script write each step to an `out.log`, then verify by
  reading the log + `Get-ScheduledTask`.

**Per-desk Fib Station tasks (trading-system-overhaul-2026-07-23):**
- Desk register script: `scripts/cron/register-fib-cron-desk.ps1 -Desk <alpaca-1|alpaca-2|moomoo>`
- One-shot wrapper for all 3 (created 2026-08-09): `scripts/cron/register-all-desks.ps1`
- Task names: `FibStationCron-alpaca-1`, `FibStationCron-alpaca-2`, `FibStationCron-moomoo`
- The desk script REFUSES to run while the legacy all-desks `FibStationCron`
  task exists (double-execution guard). Unregister the legacy task first if present.
- Preflight: confirm `.venv\Scripts\pythonw.exe` and `scripts\cron\fib_cron.py` exist.
- Start without logon: `Start-ScheduledTask -TaskName FibStationCron-<desk>`
- Verify real daemons (not just task state): tail `scripts/cron/runner_<desk>.log` —
  fresh "Scan complete" lines = live. moomoo desk stays in reconnect loop until
  Moomoo OpenD (port 11111) is up; that is expected.

## 3. CORRECTION: -RunLevel Highest silently refuses scheduled launches (2026-08-09)

**Biggest gotcha of all.** `-RunLevel Highest` (copied from the legacy all-desks
script) makes Task Scheduler SILENTLY refuse every scheduled launch for accounts
without the **"Log on as a batch job"** Windows right — registration succeeds,
the task shows `Ready`/`Running` when manually started, but logon and interval
triggers never fire, and there is NO error anywhere. The task does need admin.

These per-desk tasks only run `pythonw.exe fib_cron.py poll --desk=...` against
files the user owns — **no admin rights needed**. The correct run level is
`-RunLevel Limited`.

**Rule:** use `Limited` (or omit RunLevel) for any scheduled task that launches a
user-owned process (pythonw, node, scripts). Reserve `Highest` for tasks that
genuinely require elevation. When copying a register script, do not inherit its
RunLevel blindly — check whether the action actually needs admin.

**Verify the run level:** `(Get-ScheduledTask -TaskName X).Principal.RunLevel`
must be `Limited` (or `0`) for user-process tasks, not `Highest` (or `1`).

**Re-register pattern (unregister first, one elevated shot):**
```powershell
Get-ScheduledTask -TaskName FibStationCron-$desk -ErrorAction SilentlyContinue |
    Unregister-ScheduledTask -Confirm:$false
& .\scripts\cron\register-fib-cron-desk.ps1 -Desk $desk
```
Full sequence implemented in `scripts/cron/register-all-desks.ps1` (logs to
`register-all-desks.out.log`, prints task/state/runlevel at the end).
After re-registering, start + confirm the daemon is actually executing (fresh
`runner_<desk>.log` line), not just that the task shows Running.