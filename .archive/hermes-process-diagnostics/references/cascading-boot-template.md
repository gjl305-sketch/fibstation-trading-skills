# Cascading Boot Template (Windows)

The pattern: **sequential, fail-fast, visible log.** Each step waits for the
previous to be healthy before starting the next. No parallel spawning. Total
budget 120s, fail-fast with visible log on any link broken.

## Why Cmd.exe, Not PowerShell

The cascade uses `.cmd`, NOT `.ps1`, because:
- cmd.exe starts ~5x faster on cold boot (no CLR, no module load)
- cmd.exe has no `$var` expansion issues when called from Task Scheduler
- PowerShell errors are opaque; cmd errors are direct
- The only PowerShell call is a tiny TCP probe embedded inline, used only
  to wait for a port

The `register_cascade_task.ps1` wrapper is the one PowerShell component
(because Task Scheduler COM interop is much cleaner from PS).

## `boot_cascade.cmd`

```cmd
@echo off
setlocal EnableDelayedExpansion

set LOG=%LOCALAPPDATA%\<service-name>\boot.log
set REPO=<absolute-path-to-service>
set PY=C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\pythonw.exe

if not exist "%LOG%" mkdir "%LOG%" 2>nul

echo [%date% %time%] Boot cascade start >> %LOG%

REM Step 1: Wait for Docker daemon (com.docker.service)
echo [%date% %time%] Step 1: waiting for Docker daemon >> %LOG%
powershell -NoProfile -Command "$s=Get-Service com.docker.service -ErrorAction SilentlyContinue; if ($s.Status -ne 'Running') { Start-Service com.docker.service }; $t=Get-Date; while((Get-Date) -lt $t.AddSeconds(60)){ if ((Get-Service com.docker.service).Status -eq 'Running') { exit 0 }; Start-Sleep 2 }; exit 1"
if %ERRORLEVEL% NEQ 0 (
  echo [%date% %time%] FAIL: Docker daemon did not start in 60s >> %LOG%
  exit /b 1
)

REM Step 2: Wait for Honcho :8000
call :wait_port 127.0.0.1 8000 60
if %ERRORLEVEL% NEQ 0 (
  echo [%date% %time%] FAIL: Honcho :8000 not healthy in 60s >> %LOG%
  exit /b 1
)

REM Step 3: Start bridge sidecar
start "Bridge Sidecar" /MIN "%PY%" "%REPO%\bridge_sidecar.py"

REM Step 4: Wait for bridge port
call :wait_port 127.0.0.1 8081 30
if %ERRORLEVEL% NEQ 0 (
  echo [%date% %time%] FAIL: bridge :8081 not healthy in 30s >> %LOG%
  exit /b 1
)

REM Step 5: Start user-facing service
start "User Service" /MIN "%PY%" "%REPO%\service_main.py"

REM Step 6: Wait for service port + open browser
call :wait_port 127.0.0.1 5000 30
if %ERRORLEVEL% NEQ 0 (
  echo [%date% %time%] FAIL: service :5000 not healthy in 30s >> %LOG%
  exit /b 1
)
start "" http://127.0.0.1:5000

echo [%date% %time%] Boot cascade complete >> %LOG%
exit /b 0

:wait_port
powershell -NoProfile -Command "$t=Get-Date; while((Get-Date) -lt $t.AddSeconds(%3)){ try { $c=New-Object Net.Sockets.TcpClient; $c.BeginConnect('%1',%2,$null,$null)|Out-Null; Start-Sleep -Milliseconds 200; if ($c.Connected) { $c.Close(); exit 0 } } catch {}; Start-Sleep 1 }; exit 1"
exit /b %ERRORLEVEL%
```

## `register_cascade_task.ps1`

Idempotent — safe to re-run. Uses Logon trigger with 30s delay.

```powershell
param(
  [Parameter(Mandatory=$true)][string]$TaskName,
  [Parameter(Mandatory=$true)][string]$CascadeCmdPath,
  [Parameter(Mandatory=$true)][string]$WorkingDir
)

$action = New-ScheduledTaskAction `
  -Execute "cmd.exe" `
  -Argument "/c `"$CascadeCmdPath`"" `
  -WorkingDirectory $WorkingDir

$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME -Delay "PT30S"

$settings = New-ScheduledTaskSettingsSet `
  -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries `
  -StartWhenAvailable `
  -ExecutionTimeLimit (New-TimeSpan -Hours 0) `
  -RestartCount 5 `
  -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask `
  -TaskName $TaskName `
  -Action $action `
  -Trigger $trigger `
  -Settings $settings `
  -Force | Out-Null

Write-Output "Task '$TaskName' registered (Logon trigger, 30s delay, restart on fail)"
```

## Diagnostic Walk-Back

When a service is down, walk the cascade backward to find the broken link:

| Symptom | Check | Fix |
|---------|-------|-----|
| User-facing port down | Was cascade even called? | `Get-ScheduledTask \| grep <task>` |
| Cascade logged "Step N FAIL" | Read `%LOCALAPPDATA%\<service>\boot.log` | Follow the `FAIL:` line |
| Docker daemon step fails | `Get-Service com.docker.service` | `Start-Service com.docker.service` |
| Honcho step fails | `docker ps --filter name=germi-api-1` | `docker start germi-api-1` |
| Bridge step fails | Check `<service>\bridge.err.log` | Inspect bridge log for import / port errors |
| Service step fails | Check `<service>\service.err.log` | Inspect service log for crash trace |

Total time to diagnose: ~30s with the log + a 5-step walk-back. Without the
cascade, the same failure takes 5-10 minutes of guessing.

## Why Fail-Fast > Retry-Forever

The cascade fails fast on any broken link:
- A silent retry loop hides the real problem
- A fail-fast log entry tells the user exactly which link broke
- User can fix the upstream and re-trigger the cascade by re-running the .cmd
- Task Scheduler's RestartCount=5 / RestartInterval=1min handles transient flakiness

Default: fail-fast. Set RestartCount=0 for retry-forever.
