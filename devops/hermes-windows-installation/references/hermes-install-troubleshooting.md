# Hermes Install Troubleshooting

## Common Issues
### MSYS Platform Rejection
- Error: `unsupported platform: MSYS_NT-10.0-19045. On Windows use install.ps1.`
- Cause: `check_platform()` in `scripts/install.sh` rejects MSYS platforms
- Fix: Use PowerShell `setup-hermes.ps1` instead of bash `install.sh`

### No Pinned uv Build
- Error: `no pinned uv build for this platform`
- Cause: uv bootstrap target not mapped for the host
- Fix: Ensure pm/lock.json exists or install pm first

### Existing Installation Confirmed
- Always run `hermes --version` before fresh install
- If Hermes is already functional, the install is complete
- This session confirmed: v0.23.2, Python 3.14.9, uv 0.11.3