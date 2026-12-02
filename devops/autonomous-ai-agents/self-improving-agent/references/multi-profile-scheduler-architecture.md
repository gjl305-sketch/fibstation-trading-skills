# Multi-Profile Scheduler Architecture (June 15, 2026)

## Context
During a full system audit, discovered that cron jobs are distributed across multiple Hermes profiles rather than centralized in the default profile.

## Profile Layout
| Profile | Jobs | Active? | Notes |
|---------|------|---------|-------|
| **default** | 33 total, 2 enabled | No | Only `script-loop-runner` + `scanner-auto-optimizer-daily` active. Duplicate trading jobs disabled to prevent double execution. |
| **cloudforge** | 31/31 enabled | **YES** | Actual active scheduler. 26 ok, 4 fixed, 1 never_run. |
| **hermes-trading** | 31/31 enabled | Yes (duplicate) | Telegram gateway profile. Enabling jobs here while cloudforge runs them causes duplicate execution. |

## Key Findings
1. **cloudforge is the authoritative scheduler** — all 31 trading jobs run there.
2. **default profile keeps duplicate jobs disabled** — intentional to prevent double execution.
3. **hermes-trading has Telegram configured** — but enabling its jobs while cloudforge runs causes duplicates.
4. **4 cloudforge jobs failed with "Script not found"** — scripts were missing from `profiles/cloudforge/scripts/`.
5. **Force-running one fixed job** (`options-speculative-scan`) confirmed the fix: `last_status: "ok"`, `last_delivery_error: null`.

## Fix Applied
- Copied 4 missing scripts to `profiles/cloudforge/scripts/`:
  - `scan_options_cron.py`
  - `stock-monitor.py`
  - `stock-eod.py`
  - `daily-heatmap-report.py`
- Copied 15 unique scripts to `profiles/hermes-trading/scripts/` for future enablement.

## Verification Commands
```bash
# Check all profiles at once
python3 -c "
import json, glob, os
for p in glob.glob('/c/Users/germi/AppData/Local/hermes/profiles/*/cron/jobs.json'):
    with open(p) as f: d=json.load(f)
    enabled=sum(1 for j in d['jobs'] if j.get('enabled', False))
    print(f'{os.path.basename(os.path.dirname(os.path.dirname(p)))}: {enabled}/{len(d[\"jobs\"])} enabled')
"
```

## Critical Warning
**Never enable identical jobs in multiple profiles without understanding the scheduler architecture.** This causes:
- Duplicate Telegram alerts
- Double position checks
- Conflicting trade signals
- Potential over-trading

If you want hermes-trading to be the sole scheduler, disable cloudforge jobs first.

## Related
- `references/cross-profile-cron-architecture.md` — general pattern for shared cron jobs across profiles
- `references/cron-job-path-concatenation-bug.md` — path resolution issue when scheduler prepends profile scripts dir
