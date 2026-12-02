# WSL Distro Corruption and Deletion

## Symptom: WSL Distro Returns E_UNEXPECTED

When `wsl.exe -d <Distro>` returns:
```
Catastrophic failure
Error code: Wsl/Service/CreateInstance/E_UNEXPECTED
```

The distro is corrupted beyond recovery. All of these will also fail:
- `wsl.exe -d Ubuntu -- bash -c "any command"` — hangs then E_UNEXPECTED
- `\\wslocalhost\Ubuntu\home\germ\` — UNC path not accessible
- `wsl.exe --export Ubuntu backup.tar` — `bsdtar: Couldn't visit directory: Unknown error -1`
- `wsl.exe -l -v` — shows distro as "Stopped" (never recovers)

## Recovery Steps

1. **Attempt graceful shutdown:** `wsl.exe --shutdown`
   - If the distro was already corrupted, this may **silently remove it**
   - Verify: `wsl.exe -l -v` — if the distro is gone, shutdown deleted it

2. **If distro still shows as Stopped:** `wsl.exe --unregister <Distro>`

3. **If `wsl --unregister` says "no distribution with the supplied name":**
   - The distro was already removed by `--shutdown`
   - Nothing left to recover

## Prevention

- **Back up WSL data regularly:** `wsl.exe --export <Distro> backup.tar` (works only while distro is healthy)
- **Keep critical data on the Windows side:** Hermes memories, skills, and configs should live on Windows (primary) with WSL as secondary
- **Don't run `wsl --shutdown` casually** on a corrupted distro — it may delete the instance

## What's Lost

When a WSL distro dies:
- All files under `/home/<user>/` — Hermes agent state, skills, scripts, honcho Docker data
- All Docker containers running inside the distro
- All cron jobs managed by the Hermes instance in that distro
- The ext4 filesystem is gone — no file-level recovery possible

## Session: 2026-05-30

Ubuntu WSL distro died during a migration session. Migration completed using data read BEFORE the distro died. Post-mortem: `wsl --shutdown` confirmed deletion. Remaining WSL distros: docker-desktop, Debian (both healthy).
