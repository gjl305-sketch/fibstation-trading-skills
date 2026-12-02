# Cloudforge: Active Cron Scheduler Discovery (2026-06-15)

## Architecture

This system uses a **dedicated scheduler profile** named `cloudforge` that runs all trading cron jobs. The `default` and `hermes-trading` profiles have the **same jobs but intentionally disabled** to prevent double execution.

### Profiles as of 2026-06-15

| Profile | Jobs | Active? | Role |
|---------|------|---------|------|
| **cloudforge** | 31/31 ✅ enabled | **Active scheduler** | Runs all trading cron jobs — scanners, stop monitors, bots, reporters |
| **default** | 2/33 enabled | Only `script-loop-runner` + `scanner-auto-optimizer-daily` | CLI orchestrator — its duplicates are intentionally disabled |
| **hermes-trading** | 0/31 enabled | Telegram gateway only | Sessions run interactively; has no scripts/ dir for cron execution |

## Diagnostic Commands

### Find the active scheduler profile
```bash
# Check ALL profiles' raw jobs.json to find which has enabled: true
cat /c/Users/germi/AppData/Local/hermes/profiles/*/cron/jobs.json 2>/dev/null | \
python3 -c "
import json,sys
d=json.load(sys.stdin)
for j in d['jobs']:
    print(f'{j[\"name\"]}: enabled={j[\"enabled\"]}, status={j.get(\"last_status\",\"?\")}')
"
```

### Check cloudforge health specifically
```bash
python3 -c "
import json
cf = json.load(open('C:/Users/germi/AppData/Local/hermes/profiles/cloudforge/cron/jobs.json'))
ok = [j for j in cf['jobs'] if j.get('last_status') == 'ok']
err = [j for j in cf['jobs'] if j.get('last_status') == 'error']
print(f'{len(ok)} ok, {len(err)} error')
for j in err:
    print(f'  {j[\"name\"]}: {j.get(\"last_error\",\"?\")[:120]}')
"
```

## Design Intent

- **cloudforge** is the **single source of truth** for cron job scheduling. All cron jobs are configured as duplicates across profiles, but only cloudforge has `enabled: true`.
- **default** profile's jobs are `enabled: false` — this is intentional, NOT a crisis. The default profile runs only `script-loop-runner` (logs) and `scanner-auto-optimizer-daily` (optimization reports).
- **hermes-trading** has no scripts/ directory at all — enabling its jobs would fail with "Script not found" errors across all 31 jobs.
- **When you see `31/33 jobs disabled` in the default profile**: do NOT panic. Check cloudforge first. It's working as designed.

## Script-Not-Found Fix Pattern

When cloudforge jobs error with "Script not found: .../profiles/cloudforge/scripts/<script>.py":

1. The script exists in `$HERMES_HOME/scripts/` (the main scripts dir)
2. It's missing from `$HERMES_HOME/profiles/cloudforge/scripts/`
3. Fix: `cp <script> $HERMES_HOME/profiles/cloudforge/scripts/`

This happens because profiles have their own scripts/ directory that the scheduler resolves against. When a profile's jobs.json references a script by name, the scheduler looks in that profile's scripts/ dir first.

Affected in 2026-06-15 session:
- `scan_options_cron.py` → missing from cloudforge/scripts/
- `stock-monitor.py` → missing from cloudforge/scripts/
- `stock-eod.py` → missing from cloudforge/scripts/
- `daily-heatmap-report.py` → missing from cloudforge/scripts/

## Verification

```bash
# After fixing, force-run one affected job to verify:
hermes cron run <job_id>
# Check cron list for updated status:
cronjob list  # Look for last_status: "ok" and last_delivery_error: null
```

## Cross-Reference

- Self-improving-agent Common Traps: "cronjob list shows only current profile"
- Self-improving-agent Proactive Behavior #8: "Cron Job Health Verification"
- `references/cross-profile-cron-architecture.md` — General cross-profile cron architecture