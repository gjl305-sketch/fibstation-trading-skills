# Windows AppX / Sideloaded Application Launch Pattern

Modern Windows apps (especially from the Microsoft Store) are packaged as AppX/MSIX and run through a virtual filesystem. Their executables are NOT in `%ProgramFiles%` — they live under `%ProgramFiles%\WindowsApps\` (locked directory) with symlinks in the user's `%LOCALAPPDATA%\Microsoft\WindowsApps\` folder.

## Discovery Procedure

When you need to find and launch a packaged Windows app (Pieces OS, Pieces Desktop, etc.):

### 1. Search for installed directories
```bash
ls -la "/c/Program Files/Vendor/App" 2>/dev/null
ls -la "/c/Users/user/AppData/Local/Vendor/App" 2>/dev/null
ls -la "/c/Users/user/AppData/Local/Microsoft/WindowsApps/" 2>/dev/null
ls -la "/c/Users/user/AppData/Local/Packages/PackageName" 2>/dev/null
```

### 2. Find the AppX symlink
AppX packages create symlinks under `Microsoft/WindowsApps/`:
```
os_server.exe -> /c/Program Files/WindowsApps/com.Vendor.Version/PsfLauncher64.exe
pieces_for_x.exe -> /c/Program Files/WindowsApps/com.Vendor.Desktop/PsfLauncher64.exe
```
The actual binary is `PsfLauncher64.exe` (the AppX runtime shim). Use the symlink as the entry point.

### 3. Launch via the symlink
```bash
# Correct path
"/c/Users/germi/AppData/Local/Microsoft/WindowsApps/pieces_for_x.exe"
```

### 4. Verify process + endpoint
```bash
# Check process
powershell.exe -Command "Get-Process -Name '*pieces*' | Select-Object ProcessName,Id"
# Check HTTP endpoint
curl -s -o /dev/null -w "%{http_code}" http://localhost:PORT/endpoint --connect-timeout 5
# 400 = alive (understands MCP protocol)
# 000 = dead (connection refused)
```

## Known Apps on This Machine

| App | Symlink Path | Port | Purpose |
|-----|-------------|------|---------|
| Pieces OS | `..PiecesOS_84gz00a5z79wr/os_server.exe` | 39300 | MCP backend, code snippet memory |
| Pieces Desktop | `pieces_for_x.exe` | GUI | Desktop browser for snippets |

## Pitfalls

- **Do NOT read `%ProgramFiles%\WindowsApps\`** — locked by system. Use `%LOCALAPPDATA%\Microsoft\WindowsApps\` symlinks.
- **AppX launchers take 5-15s** first start. Wait before checking.
- **`--version` starts the full app** — doesn't just print and exit. Use timeout.
- **AppX apps work from MSYS bash** — symlinks are accessible.
- **Multiple node processes appear** — normal (Electron/Flutter runtime).