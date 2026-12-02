# Session Learnings — 2026-08-06

## Moomoo OpenD Stream Reconnection

**Problem**: After restarting Moomoo OpenD (kill + relaunch), Fib Station's Moomoo stream clients remain in a stale "unavailable" state. `GET /api/streams/status` shows `moomoo:market` and `moomoo:account` as `"offline"` with reason "OpenD unavailable at 127.0.0.1:11111" — even though `socket.create_connection(('127.0.0.1', 11111))` succeeds with TCP OK.

**Root cause**: Fib Station's Moomoo SDK stream clients hold a stale connection to the old OpenD process. When OpenD is killed and restarted, the SDK clients don't auto-reconnect — they need the Fib Station server process to be restarted so the SDK re-initializes its protobuf connections.

**Fix**: After restarting OpenD, restart Fib Station. Do NOT assume LISTENING on 11111 = streams are working. Verify with `GET /api/streams/status` and confirm `moomoo:market` state is `"live"`.

## Honcho Docker Containers After Sleep/Resume

**Problem**: All 4 Honcho containers (germi-api-1, germi-deriver-1, germi-redis-1, germi-database-1) and OmniRoute can show `Exited` status after Docker Desktop restarts or system sleep/resume.

**Root cause**: Docker Desktop's `--restart unless-stopped` policy does NOT always survive Docker Desktop restarts or system sleep. Containers can show `Exited` even when Docker Desktop is running.

**Fix**: Check with `docker ps --all` (not just `docker ps`). If Exited, restart with:
```bash
docker start germi-api-1 germi-deriver-1 germi-redis-1 germi-database-1
docker start omniroute
```

## Task Scheduler Access Denied

**Problem**: `schtasks /create` returns "Access is denied" for non-admin users.

**Fix**: Use the VBS Startup folder approach instead. The `FiboStack.vbs` in `C:\Users\germi\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\` is the working boot method for non-admin users.

If Task Scheduler entries are needed, run `schtasks` from an elevated PowerShell prompt (Run as Administrator).

## VBS Boot Launcher Now Includes Buzz

The `FiboStack.vbs` in the Startup folder now cascades:
1. Docker Desktop (silent)
2. Wait 10s
3. Fib Station via `start-fib-station.ps1 -NoBrowser`
4. Wait 5s
5. Buzz desktop app (`buzz-x86_64-pc-windows-msvc.exe`)

This replaces the older `FiboStack.vbs` that only launched Docker + Fib Station.

## Buzz Desktop App Location

- CLI binary: `C:\Users\germi\buzz\desktop\src-tauri\binaries\buzz-x86_64-pc-windows-msvc.exe`
- Relay Docker container: `buzz-prod-relay-1` (port 3000)
- Relay health: `curl http://127.0.0.1:3000/health`
- Buzz is NOT installed as a `.exe` in `AppData\Local\Programs` — it's built from source in `~/buzz/desktop/`
