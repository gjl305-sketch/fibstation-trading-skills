# Cron workdir retarget (2026-08-05)

## Symptom
- Multiple `no_agent` crons: `last_status: error`
- `last_error` / `executions.db.error`: `Script not found: C:\Users\germi\AppData\Local\hermes\scripts\<script>.py`
- Four phase-split jobs paused after failures:
  - `ruthless-premarket` → `ruthless-premarket.py`
  - `ruthless-premarket-acct2` → `ruthless-premarket-acct2.py`
  - `ruthless-rth-acct1` → `ruthless-rth.py`
  - `ruthless-rth-acct2` → `ruthless-rth-acct2.py`
- Also hit enabled jobs: moomoo/crypto scalpers, eod-flatten, position-alert, performance-review

## Root cause
`C:\Users\germi\AppData\Local\hermes\scripts` emptied during migration (~2026-08-05 06:11). Live code remained at:

`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\scripts`

## User correction
Do **not** copy the tree back into hermes/scripts. **Point `workdir` at the new dir.**

## Fix recipe
1. Backup `cron/jobs.json` and any profile `cron/jobs.json`.
2. For every job with `script` set: `workdir = Desktop\...\scripts`.
3. Replace absolute old paths inside `prompt` strings.
4. Confirm each `script` filename exists under the new workdir.
5. Do not unpause jobs unless asked.
6. Optional verify: `cronjob action=run` on one low-risk job after market hours, or dry import check.

## Files touched this session
- `AppData/Local/hermes/cron/jobs.json` (+ `.bak-20260805-pathfix`)
- `AppData/Local/hermes/profiles/hermes-trading/cron/jobs.json` (+ bak)

## Evidence source
`AppData/Local/hermes/cron/executions.db` table `executions.error` — authoritative path tried by scheduler.
