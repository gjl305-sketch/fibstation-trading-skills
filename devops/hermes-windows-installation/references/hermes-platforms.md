# Hermes Platform Compatibility

## Supported Platforms
- **Linux** (glibc, musl variants): Full support via `install.sh`
- **Darwin/macOS**: Full support via `install.sh`
- **Windows MSYS2**: Not supported by bash `install.sh`; use PowerShell `setup-hermes.ps1`
- **Windows native**: Not supported by bash `install.sh`; use PowerShell `setup-hermes.ps1`
- **Termux**: Not supported; use APT package instead

## Detection
The platform check runs in `check_platform()` at `scripts/install.sh:444`:\n```bash
case "$(uname -s 2>/dev/null)" in
  Linux*) : ;;
  Darwin*) : ;;
  *) fail "unsupported platform: $(uname -s). On Windows use install.ps1." unsupported_platform ;;
esac
```\n\n## Workarounds
- MSYS/Windows: Use `setup-hermes.ps1` via PowerShell
- Verify existing installation with `hermes --version` before fresh install