# 2026-06-06 Session: Persistence, Telegram Delivery, Disk Hygiene

## 1. Dynamic Symbol Loading (No Hardcoded Tickers)

**User preference**: "bro i dont want any hardcoded symbols.. never"

**Fix**: Every symbol-consuming tool/script must use `--dynamic` mode or fetch from CoinGecko API.

**Implementation** in `alpaca_ws_client.py`:
```python
python alpaca_ws_client.py --dynamic
# Fetches top 10 crypto by volume from CoinGecko + open positions from Alpaca
```

**Verification**: Run `python alpaca_ws_client.py --dynamic` — output should show
"Initi loading X symbols from CoinGecko + positions" with no hardcoded symbol list.

**Files that needed updating** (in this session):
- `start-ws-stream.bat` — changed from `--symbols BTC/USD,...` → `--dynamic`
- `prefill_boot.md` — changed from hardcoded → `--dynamic`
- `crypto-trading-bot` skill SKILL.md — changed usage example to `--dynamic`

## 2. Windows Task Scheduler Persistence

**Problem**: Hermes `terminal(background=true)` processes get killed by SIGTERM when session ends.

**Solution**: Use `pythonw` (no console window) + Windows Task Scheduler.

**Steps**:
1. Create `.bat` wrapper with `pythonw -u` instead of `python3`
2. Load env vars from `.env` in the script (NOT hardcoded in .bat or prefill_boot.md)
3. Register with **Logon trigger** (NOT Boot trigger — see pitfall below):
```powershell
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:COMPUTERNAME\$user"
$trigger.Delay = "PT30S"
Register-ScheduledTask -TaskName "ServiceName" -Action $action -Trigger $trigger -Settings $settings
```
4. Verify: `powershell -Command "Get-ScheduledTask -TaskName 'ServiceName' | Select-Object -ExpandProperty Actions | Select-Object Execute"`

**CRITICAL PITFALL — Boot vs Logon trigger**:
- `/sc onstart` = Boot trigger — runs BEFORE user login, processes can't access display, may fail silently
- `-AtLogOn` = Logon trigger — runs AFTER user logs in, processes work normally
- ALWAYS use Logon trigger for services that need user environment (python, display, network auth)
- Boot trigger is only appropriate for kernel-level services that must run before any user session

**Example from this session (fixed)**:
- WS stream: `HermesWSStream` (Logon + 30s delay)
- Dashboard: `HermesDashboard` (Logon + 45s delay)
- Gateway: `Hermes_Gateway` (Logon, no delay)

## 3. Telegram Delivery Audit

**Problem**: Some cron jobs had `deliver: "local"` instead of `"origin"`, so scans ran but never reached the user.

**Fix**:
1. `cronjob list` — identify all jobs with `deliver: "local"` that should be user-facing
2. `cronjob update job_id=<id> deliver=origin` — update each
3. Force-run: `cronjob run <id>` — verify `last_delivery_error: null`
4. Send test: `send_message(action="send", target="telegram")` — confirm 2-way

**Batch update pattern**:
```python
# Jobs that should deliver to Telegram (not local):
jobs_to_fix = ["dd9e9470d2e2", "6e1051b1fbdb"]  # small-cap-gappers, crypto-movers-24-7
for jid in jobs_to_fix:
    cronjob(action="update", job_id=jid, deliver="origin")
```

## 4. Disk Hygiene Pattern

**Problem**: C: drive at 96% (9.8GB free) after pip/Docker/Node.js infrastructure build-up.

**Win** (freed ~23GB → 87% / 33GB free):
```bash
python3 -m pip cache purge                           # −332MB
docker system prune -af --volumes                     # orphaned volumes/images
npm cache clean --force                               # if node_modules present
# Hermes config: up to 2GB for checkpoints
hermes config set checkpoints.max_total_size_mb 2000
hermes config set checkpoints.retention_days 90
```
