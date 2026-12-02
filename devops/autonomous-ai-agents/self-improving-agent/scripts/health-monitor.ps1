<#
.SYNOPSIS
Hermes Health Monitor - Runs every 5 minutes via Task Scheduler
Verifies all critical services and restarts failed ones

.NOTES
Called by HermesHealthMonitor scheduled task (every 5 min)
#>

# Configuration
$HERMES_HOME = "C:\Users\germi\AppData\Local\hermes"
$LOG_FILE = "$HERMES_HOME\logs\health-monitor.log"
$TELEGRAM_ALERT = $false  # Set to $true to enable Telegram alerts

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logEntry = "[$timestamp] [$Level] $Message"
    Add-Content -Path $LOG_FILE -Value $logEntry
    Write-Host $logEntry
}

function Send-TelegramAlert {
    param([string]$Message)
    if ($TELEGRAM_ALERT) {
        & "$HERMES_HOME\hermes.exe" chat -q "HEALTH ALERT: $Message" 2>$null
    }
}

function Check-Process {
    param([string]$Name, [string]$CheckCommand, [scriptblock]$RestartAction)
    try {
        $result = Invoke-Expression $CheckCommand
        if ($result -and $result.ExitCode -eq 0) {
            Write-Log "$Name: HEALTHY"
            return $true
        } else {
            Write-Log "$Name: UNHEALTHY - $result" "WARN"
            if ($RestartAction) {
                Write-Log "Restarting $Name..." "WARN"
                & $RestartAction
                Start-Sleep -Seconds 5
                return (Check-Process -Name $Name -CheckCommand $CheckCommand)
            }
            return $false
        }
    } catch {
        Write-Log "$Name: ERROR - $_" "ERROR"
        if ($RestartAction) {
            Write-Log "Restarting $Name..." "WARN"
            & $RestartAction
            Start-Sleep -Seconds 5
            return (Check-Process -Name $Name -CheckCommand $CheckCommand)
        }
        return $false
    }
}

# Main health check
Write-Log "=== HERMES HEALTH CHECK START ==="

$allHealthy = $true

# 1. Gateway process
$gatewayOk = Check-Process -Name "Hermes Gateway" -CheckCommand `
    "Get-Process hermes* -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*hermes*' -and $_.MainWindowTitle -like '*gateway*' }" `
    -RestartAction { & "$HERMES_HOME\hermes.exe" gateway start }
if (-not $gatewayOk) { $allHealthy = $false }

# 2. Dashboard server
$dashboardOk = Check-Process -Name "Dashboard Server" -CheckCommand `
    "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8767/' -TimeoutSec 3 -UseBasicParsing; $r.StatusCode -eq 200 } catch { $false }" `
    -RestartAction { 
        Start-Process python3 -ArgumentList "$HERMES_HOME\scripts\dashboard-server.py 8767" -WindowStyle Hidden
    }
if (-not $dashboardOk) { $allHealthy = $false }

# 3. Headroom proxy
$headroomOk = Check-Process -Name "Headroom Proxy" -CheckCommand `
    "try { $r = Invoke-WebRequest -Uri 'http://localhost:8787/health' -TimeoutSec 3 -UseBasicParsing; ($r | ConvertFrom-Json).status -eq 'healthy' } catch { $false }" `
    -RestartAction {
        docker start headroom-proxy 2>$null
    }
if (-not $headroomOk) { $allHealthy = $false }

# 4. Docker containers
$dockerOk = $true
$containers = @("germi-api-1", "germi-deriver-1", "germi-database-1", "germi-redis-1")
foreach ($c in $containers) {
    $status = docker inspect $c --format '{{.State.Status}}' 2>$null
    if ($status -ne "running") {
        Write-Log "Docker $c: $status (expected running)" "WARN"
        docker start $c 2>$null
        $dockerOk = $false
    } else {
        Write-Log "Docker $c: running"
    }
}
if (-not $dockerOk) { $allHealthy = $false }

# 5. Gateway PID file
$pidFile = "$HERMES_HOME\gateway.pid"
if (Test-Path $pidFile) {
    $pid = Get-Content $pidFile -Raw
    $proc = Get-Process -Id $pid -ErrorAction SilentlyContinue
    if (-not $proc) {
        Write-Log "Gateway PID file exists but process $pid not found" "WARN"
        $allHealthy = $false
    } else {
        Write-Log "Gateway PID $pid: running"
    }
} else {
    Write-Log "Gateway PID file not found" "WARN"
    $allHealthy = $false
}

# 6. Telegram connectivity (netstat)
$telegramOk = netstat -ano | Select-String "149.154" | Measure-Object | Select-Object -ExpandProperty Count
if ($telegramOk -gt 0) {
    Write-Log "Telegram connectivity: $telegramOk connections"
} else {
    Write-Log "Telegram connectivity: NO active connections" "WARN"
    $allHealthy = $false
}

# Summary
if ($allHealthy) {
    Write-Log "=== ALL SYSTEMS HEALTHY ==="
} else {
    Write-Log "=== SOME SYSTEMS UNHEALTHY - CHECK LOGS ===" "ERROR"
    Send-TelegramAlert "Hermes Health Check FAILED - see $LOG_FILE"
}

Write-Log "=== HERMES HEALTH CHECK COMPLETE ==="
exit $([int](-not $allHealthy))