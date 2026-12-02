# Windows Boot Persistence for Trading Infrastructure

Pattern from 2026-06-06 session — Hermes background processes are session-scoped (killed by SIGTERM on session end). For 24/7 operation, use Windows Task Scheduler with `pythonw` instead of `python`.

## Problem

```
terminal(background=true, command="python3 -u server.py")
```
This works during the current Hermes session turn, but the process gets SIGTERM (-15) when the session ends. WS streams and dashboard servers stop.

## Solution: Task Scheduler + pythonw

### Batch File Pattern

Create `.bat` files using `pythonw` (no console window) instead of `python`:

```bat
@echo off
cd /d C:\Users\germi\hermes-trading\scripts
pythonw -u alpaca_ws_client.py --symbols BTC/USD,ETH/USD,SOL/USD,QQQ,SPY
```

### Registration

```cmd
schtasks /create /tn "HermesWSStream" /tr "C:\Users\germi\AppData\Local\hermes\scripts\start-ws-stream.bat" /sc onstart /delay 0000:30 /ru germi /it /f
```

Parameters explained:
- `/tn "Name"` — Task name in Scheduler
- `/tr "path"` — Batch file to run
- `/sc onstart` — Trigger: at system startup
- `/delay 0000:30` — 30-second delay after boot
- `/ru germi` — Run as this user
- `/it` — Interactive (runs on user logon)
- `/f` — Force overwrite if task exists

### Verification

```cmd
schtasks /query /tn "HermesWSStream" /fo LIST
```
Expected: Status: Ready

## Infrastructure Registered

| Task | Batch File | Delay | What It Runs |
|------|-----------|-------|-------------|
| `HermesWSStream` | `start-ws-stream.bat` | 30s | `alpaca_ws_client.py` — BTC/ETH/SOL/QQQ/SPY |
| `HermesDashboard` | `start-dashboard.bat` | 45s | `dashboard-server.py` — localhost:8767 |

## Security Note

Batch files contain API keys in plaintext. Ensure the file is only readable by the user:
```cmd
icacls C:\Users\germi\AppData\Local\hermes\scripts\start-ws-stream.bat /inheritance:r /grant germi:F
```