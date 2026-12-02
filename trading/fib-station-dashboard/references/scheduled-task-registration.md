# Windows Scheduled Task registration for per-desk daemons

Long-lived polling daemons (per-desk fib_cron pollers) must be registered as
scheduled tasks or a reboot silently kills that branch of the system — a desk
whose lock file is stale while sibling pollers run is dark, not failed loudly.

## Register without elevation via the COM object
`Register-ScheduledTask` throws "Access is denied" from a non-elevated
session. The `Schedule.Service` COM object registers the same logon-trigger
user task without admin:

```powershell
$svc = New-Object -ComObject Schedule.Service
$svc.Connect()
$root = $svc.GetFolder('\')
$td = $svc.NewTask(0)
$td.Settings.Enabled = $true
$td.Settings.StartWhenAvailable = $true
$td.Settings.DisallowStartIfOnBatteries = $false
$td.Settings.StopIfGoingOnBatteries = $false
$trig = $td.Triggers.Create(9)   # 9 = TASK_TRIGGER_LOGON
$trig.UserId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$trig.Repetition.Interval = 'PT30M'
$trig.Repetition.Duration = 'P365D'
$act = $td.Actions.Create(0)
$act.Path = 'C:\path\to\.venv\Scripts\pythonw.exe'
$act.Arguments = '-B "C:\path\to\fib_cron.py" poll --desk=alpaca-3'
$act.WorkingDirectory = 'C:\path\to\repo'
$root.RegisterTaskDefinition('TaskName', $td, 6, $null, $null, 0, $null)
```

## Pitfalls
- **MSYS eats backslashes in inline `-Command` strings.** A
  `$env:USERDOMAIN\$env:USERNAME` literal arrives as `:USERNAME`. Write the
  registration script to a temp `.ps1` with write_file and invoke
  `powershell -File` with a FORWARD-slash path (`C:/Users/.../register.ps1`).
- Use `[System.Security.Principal.WindowsIdentity]::GetCurrent().Name` instead
  of string-building the domain\user.
- **LastTaskResult 267009 is not an error** for a persistent poller — it is the
  "task is currently running" state for an always-on daemon. Expected.
- Stop any manually-spawned poller for the desk BEFORE starting the registered
  task (parent + child both match the cmdline filter; kill all matches) or two
  pollers run the same jobs twice and duplicate orders.
- Verify with `Get-CimInstance Win32_Process` filtered on the script name + flag
  to confirm exactly one parent+child chain per desk is alive after start.
