# Cross-Profile Cron Architecture

Discovered 2026-06-15: Cron jobs in Hermes are NOT isolated to one profile.

## Key Insight

The `cronjob(action='list')` Hermes tool shows jobs for the CURRENT profile only. But the same `jobs.json` file is shared across profiles — what you see from the default profile may show `enabled: false` while another profile (e.g. `cloudforge`) has `enabled: true` for the same job IDs.

The profile with `enabled: true` is the actual active scheduler. The default profile showing `enabled: false` is a red herring.

## How to Check the Real State

```bash
# List per profile — shows 31+ jobs each
cat $HERMES_HOME/profiles/*/cron/jobs.json | python3 -c "
import json,sys
d=json.load(sys.stdin)
for j in d['jobs']:
    print(f'{j[\"name\"]}: enabled={j[\"enabled\"]}, status={j.get(\"last_status\",\"?\")}, err={str(j.get(\"last_error\",\"\"))[:60]}')
"
```

## Count Jobs by Profile

```bash
for p in default cloudforge hermes-trading; do
  if [ "$p" = "default" ]; then
    f="$HERMES_HOME/cron/jobs.json"
  else
    f="$HERMES_HOME/profiles/$p/cron/jobs.json"
  fi
  [ -f "$f" ] && echo "$p: $(python3 -c "import json; print(len(json.load(open('$f'))['jobs']))") jobs"
done
```

## Script Resolution Bug

When a cron job in a named profile (e.g. `cloudforge`) references a script like `fast-peak-scanner.py`, the scheduler looks for it in the **profile's own scripts directory** (`profiles/cloudforge/scripts/`), NOT the main scripts directory (`scripts/`). If the profile's scripts dir is empty, the job errors with:

```
Script not found: C:\Users\...\profiles\cloudforge\scripts\fast-peak-scanner.py
```

**Fix**: Copy scripts into the profile:

```bash
mkdir -p $HERMES_HOME/profiles/<profile>/scripts/
cp $HERMES_HOME/scripts/*.py $HERMES_HOME/profiles/<profile>/scripts/
```

This affects ALL script-based (`no_agent: true`) cron jobs in that profile. Agent-based jobs (`no_agent: false`, no script path) are unaffected.

## What `enabled: false` Actually Means

- Jobs with `enabled: false` AND `state: "scheduled"` are registered in the schedule but the current profile's cron runner does not fire them.
- Jobs with `enabled: true` AND `state: "scheduled"` WILL fire according to their crontab.
- The `enabled` flag is per-profile. Same job ID can be `enabled: true` in cloudforge but `enabled: false` in default.