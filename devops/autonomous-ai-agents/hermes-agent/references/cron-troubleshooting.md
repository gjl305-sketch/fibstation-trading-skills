# Cron Job Timeout and Delivery Failures

## Known Issue: Script Timeout → Telegram Delivery Timeout Chain

**Symptom:** A cron job shows `last_status: "error"` with `"Script timed out after 120s"` and `last_delivery_error: "Telegram send failed: Timed out"`.

**Root cause:** The script exceeds the 120s execution cap. When the script finally tries to deliver results, the overall cron job has also timed out, so the Telegram delivery itself times out.

**Fix path:**
1. **Increase the script timeout** — if the script legitimately needs more time, check if the cron runner supports a higher timeout (Hermes cron jobs inherit the agent's `gateway_timeout`).
2. **Optimize the script** — the `breakout-smallcaps.py` script was hitting Yahoo Finance rate limits. Switching to TradingView screener API resolved this (see session 2026-05-30).
3. **Add retry logic** — scripts calling external APIs should have timeout handling (90s max per request) and exponential backoff for 429 responses.
4. **Verify delivery independently** — after fixing the script, trigger a manual run with `cronjob(action='run', job_id=<id>)` and confirm Telegram delivery.

## Common Cron Error Patterns

| Error | Meaning | Fix |
|-------|---------|-----|
| `Script timed out after 120s` | Script exceeded max runtime | Optimize script or increase timeout |
| `Telegram send failed: Timed out` | Delivery failed, script may have succeeded | Check if underlying work completed; test Telegram |
| `delivery error` only | Script ran OK but result couldn't be sent | Check Telegram bot connectivity |
| `last_status: "ok"` with `delivery_error` | Script succeeded, delivery failed | Network or Telegram API issue |

## Cron Job Instance Ownership

Cron jobs are owned by the Hermes instance that created them. When syncing state between WSL and Windows:
- Do not re-import cron jobs from WSL into Windows (or vice versa) — they will duplicate.
- Each instance should manage its own jobs. The `jobs.json` is not portable.
