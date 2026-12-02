# Cross-Profile System Audit — 2026-07-15

## Context
Full system audit across 4 profiles (default, hermes-trading, moomoo, tradier) after user requested "fix all mcp servers, check all trading systems, remove and duplicate crons and processes, review and audit system."

## Key Findings

### MCP Server Architecture (Verified Correct)
- Global config.yaml: ALL broker MCPs set to `enabled: false` — intentional per-profile design
- hermes-trading: only alpaca MCP enabled
- moomoo: only moomoo MCP enabled
- tradier: only tradier MCP enabled
- No MCP duplicated across profiles — correct architecture

### Services Down (3 of 9)
| Service | Port | Status | Fix |
|---------|------|--------|-----|
| FiboStation (Dashboard) | 8767 | DOWN | Started — `python fibo_dashboard_server.py 8767` |
| Chrome Debug | 9222 | NOT LISTENING | Started Chrome with `--remote-debugging-port=9222` |
| OmniRoute | 20128 | EXITED (Docker) | `docker start omniroute` (running but unhealthy) |

### Cron Jobs (No Duplicates Found)
- 15 total jobs across 4 profiles
- Each profile has unique, non-overlapping names
- default: 9 jobs (profile-health, dispatcher, overseer, ledger, archive)
- hermes-trading: 3 jobs (alpaca-market-cycle, -position-alert, -performance-review)
- moomoo: 3 jobs (moomoo-market-cycle, -position-alert, -performance-review)
- tradier: 3 jobs (tradier-market-cycle, -position-alert, -performance-review) — never ran (credential failure)

### Stale Gainers Root Cause
**Problem**: Dashboard UI showed stale/cached gainers data
**Cause**: FiboStation (port 8767) was DOWN. This server provides live data API endpoints (`/api/hermes/health`, `/api/hermes/account`, `/api/hermes/positions`, `/api/hermes/stats`, `/api/hermes/agents`, `/api/hermes/market-clock`) to the DC frontend.
**Fix**: Started server on port 8767. Now serving real-time Alpaca data.

### Other Fixes Applied
- 80 stale crypto scripts archived to `scripts/_orphan_archive/`
- Pip cache cleared: 479 files, 484.8 MB freed
- Disk improved from 3.9 GB free to 9.5 GB free (97% → 97%)

### Remaining Issues
- Tradier credential rejected (known issue, needs replacement)
- OmniRoute unhealthy after restart
- 36 Python processes (mostly Docker-related)