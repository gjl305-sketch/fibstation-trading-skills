# Docker Desktop Won't Start — NUL-Byte Corrupted Config JSONs (Session 2026-08-22)

## Verified Failure Signature

Docker Desktop GUI opens, processes run (`Docker Desktop.exe`, `com.docker.backend.exe`),
but engine never comes up:

```
$ docker version
Client: ... OK
ERROR: failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine;
check if the path is correct and if the daemon is running:
open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

Host log gives the root cause immediately:

```
tail -30 "$LOCALAPPDATA/Docker/log/host/com.docker.backend.exe.log" | grep -iE "error|crash|daemon"
```
```
backend crashed, dumping error to file and reporting to user: initializing backend:
initializing settings loader and loading startup providers: loading settings from providers:
loading/formatting daemon config <HOME>\.docker\daemon.json: parsing JSON:
invalid character '\x00' looking for beginning of value
```

## Root Cause

Files in `%USERPROFILE%\.docker\` are all-NUL bytes (crash mid-write corruption).
Verified this session: `daemon.json` was 120 bytes of `\x00`; after fixing it and
relaunching, `windows-daemon.json` failed with the same error (28 bytes of `\x00`).

**Key pattern: errors surface one file at a time.** Fix → relaunch → read log again.
A one-shot scan of all JSONs avoids the relaunch cycle:

```bash
cd ~/.docker && for f in *.json; do n=$(tr -d '[:print:][:space:]' < "$f" | wc -c); echo "$f nonprintable=$n size=$(stat -c%s $f)"; done
```
Any file with `nonprintable == size` is pure garbage.

## Fix Procedure (validated end-to-end this session)

1. Back up corrupt files (append-only policy):
   ```bash
   cp daemon.json daemon.json.corrupt-bak-20260822
   cp windows-daemon.json windows-daemon.json.corrupt-bak-20260822
   ```
2. Replace with `{}` — this IS factory default: no custom daemon flags, registry
   mirrors, or log limits. Docker Desktop regenerates real settings on next save.
3. Restart Docker Desktop. NOTE: `taskkill //F //IM` FAILS in MSYS bash on this host
   (`Invalid argument/option - '//F'`). Use PowerShell:
   ```bash
   powershell -NoProfile -Command "Stop-Process -Name 'Docker Desktop','com.docker.backend' -Force -ErrorAction SilentlyContinue; Start-Sleep 3; Start-Process 'C:\Program Files\Docker\Docker\Docker Desktop.exe'"
   ```
4. Poll until engine is up (~20s was observed; allow up to 5 min):
   ```bash
   for i in $(seq 1 30); do docker info >/dev/null 2>&1 && break; sleep 10; done
   docker version --format 'Server: {{.Server.Version}}'
   ```
5. Recover stragglers: containers with restart policies auto-start; compose-managed
   ones without `restart: always` came up Exited this session:
   ```bash
   docker ps -a --format '{{.Names}}\t{{.Status}}'
   docker start germi-database-1 germi-redis-1   # as needed
   ```
6. Verify stack health endpoints: Honcho `curl -s http://127.0.0.1:8000/health`,
   OmniRoute `http://127.0.0.1:20128`.

## Not To Confuse With

- `settings-store.json` corruption (different file, `%APPDATA%/Docker/`) — that one
  controls GUI prefs; a valid minimal store like `{"AutoStart": false, ...}` is fine,
  leave it alone.
- WSL proxy loop / stuck distro issues — see `references/windows-docker-desktop-wsl-issues.md`.
