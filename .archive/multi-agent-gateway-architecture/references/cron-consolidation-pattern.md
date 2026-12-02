# Cron Consolidation Pattern (2026-07-14)

## Problem

Multiple Hermes profiles each had their own `cron/jobs.json` with identical 33 jobs enabled, resulting in:
- **208 total jobs** across 6 profiles (6 × 33 = 198 + duplicates)
- **4× duplicate execution** of every scanner, monitor, and bot
- **API rate limits hit** on TradingView/Alpaca despite low apparent usage
- **Telegram alert spam** (4 copies of every alert)
- **Wasted compute** and confusing logs

## Root Cause

Each profile's `jobs.json` was a full copy of the canonical scheduler. The `cloudforge` profile was the actual active scheduler (31/31 enabled), but `default`, `hermes-trading`, `moomoo`, `tradier`, `alpaca-crypto`, `jarvis` all had their own copies with varying enabled states.

## Solution: Single Root Scheduler

**Canonical scheduler location:** `C:\Users\germi\AppData\Local\hermes\cron\jobs.json`

**Profile cron directories:** Keep `jobs.json` for disaster recovery but **0 jobs enabled**.

```bash
# Verify: only root cron should have enabled jobs
cat $HERMES_HOME/profiles/*/cron/jobs.json 2>/dev/null | python3 -c "
import json, sys
d = json.load(sys.stdin)
enabled = sum(1 for j in d['jobs'] if j.get('enabled'))
print(f'{d.get(\"profile\", \"?\")}: {enabled} enabled')
"
```

## Migration Steps

1. **Identify the active scheduler** — profile with `enabled: true` majority (historically `cloudforge`)
2. **Copy its jobs.json to root cron** — `cp profiles/cloudforge/cron/jobs.json cron/jobs.json`
3. **Disable all profile crons** — `cronjob update --enabled false --job_id <id>` for each profile's jobs
3. **Update Task Scheduler** — Single `HermesWSStream` task pointing to root cron
4. **Verify** — `cronjob list` shows 25-33 enabled, all others 0

## Guardrails

- **Before enabling a cron in any profile**, run the verification script above
- **Root cron is authoritative** — if a job needs to run, enable it in root `jobs.json` ONLY
- **Profile crons are disaster recovery** — keep disabled copies, don't delete

## Cron Delivery Target Fix

Jobs with `deliver: "telegram:8219703246:21243"` (explicit chat_id) can fail with "platform 'telegram' not configured/enabled".

**Working format:** `deliver: "origin"` — let the gateway route to the default Telegram channel.

```bash
cronjob update --job_id <id> --deliver "origin"
```

## Self-Check (add to bootstrap)

```python
# In prefill_boot.md bootstrap verification:
total_enabled = sum(enabled across ALL profile jobs.json + root cron)
assert total_enabled == 33, f"Cron duplication detected: {total_enabled} enabled (expected 33)"
```