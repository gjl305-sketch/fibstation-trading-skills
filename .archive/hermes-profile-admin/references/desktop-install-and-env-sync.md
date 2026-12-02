# Hermes Desktop Install, Shortcuts & Profile .env Sync

Session-verified procedures (2026-08-22) for the desktop install fix and cross-profile key sync.

## Desktop build + shortcut fix (verified working)

### Build pipeline
`hermes desktop --build-only` runs: npm install → vite build → electron-builder `--dir`.
Output exe: `%LOCALAPPDATA%\hermes\hermes-agent\apps\desktop\release\win-unpacked\Hermes.exe`.

Verify artifacts:
- `%LOCALAPPDATA%\hermes\desktop-build-stamp.json` — contentHash + builtAt
- `apps/desktop/build/install-stamp.json` — commit hash + branch
- exe stat: ~205MB, recent mtime

### Pitfall: `--dir` builds NEVER create shortcuts
`electron-builder --dir` produces an unpacked app only. No installer runs → no `.lnk`
on Desktop or Start Menu. Symptom: "build succeeded but I don't see the app shortcut anywhere."

Fix (PowerShell via WScript.Shell):
```powershell
powershell -NoProfile -Command '$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut($env:USERPROFILE + "\Desktop\Hermes.lnk"); $s.TargetPath = "C:\Users\<user>\AppData\Local\hermes\hermes-agent\apps\desktop\release\win-unpacked\Hermes.exe"; $s.WorkingDirectory = "C:\Users\<user>\AppData\Local\hermes\hermes-agent\apps\desktop\release\win-unpacked"; $s.IconLocation = "C:\Users\<user>\AppData\Local\hermes\hermes-agent\apps\desktop\assets\icon.ico"; $s.Save()'
```
Repeat with `$env:APPDATA + "\Microsoft\Windows\Start Menu\Programs\Hermes.lnk"` for Start Menu.

Verification steps:
1. List both directories for `Hermes.lnk` (Python os.listdir avoids MSYS/PS quoting issues)
2. Read back TargetPath / WorkingDirectory / IconLocation via CreateShortcut on the existing path
3. os.stat the exe — size > 0 and mtime matches the build time

Full NSIS installer (with uninstaller): `npm run dist:win` in `apps/desktop`, NOT `--dir`.

## Cross-profile .env key parity sync

When asked to give a profile "all the API keys available in default":

1. Parse both `.env` files as key sets: lines containing `=` that don't start with `#`
2. Append every missing key=value from source to target
3. Dedupe keeping the LAST occurrence per key (later entries win)
4. Verify with set equality; report counts + MATCH status
5. Profile gateway must be restarted to pick up new env vars

Never print secret values back into chat — reference key names only.

## Windows shell pitfalls encountered during this work

- `python -c "..."` with nested quotes breaks in MSYS bash (quotes stripped). Use plain
  Python file I/O inside execute_code instead of shelling out.
- PowerShell `$env:VAR` inside double quotes gets eaten by bash before PS sees it —
  use single quotes around the whole `-Command '...'` payload.
- Compound terminal commands with multiple heredocs/paths can hit the 20-40s foreground
  timeout on this host; prefer several medium calls or plain Python file operations.
