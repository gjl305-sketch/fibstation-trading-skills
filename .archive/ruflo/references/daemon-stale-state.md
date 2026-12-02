# Windows Daemon Stale State — Verification & Recovery

This reference is consolidated into the main SKILL.md section "Stale daemon state on Windows/MSYS". The authoritative content lives there.

Key points:
- `ps -p` does NOT work from MSYS bash — use `tasklist //FI "PID eq <n>"` instead
- Verification triad: `tasklist` (process check) + `netstat -ano | findstr ":3000"` (port check) + `tail daemon.log` (worker activity)
- Recovery: remove BOTH `daemon.pid` AND `daemon-state.json` before `ruflo daemon start`