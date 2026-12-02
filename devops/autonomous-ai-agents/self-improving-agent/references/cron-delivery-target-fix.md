# Cron Delivery Target Fix — June 16, 2026

## Problem
Cron jobs with `deliver: "telegram:8219703246:21243"` fail with:
```
platform 'telegram' not configured/enabled
```
Even though other jobs with the same delivery target work fine.

## Root Cause
The explicit `telegram:chat_id:thread_id` format is fragile — depends on the profile's gateway having an active Telegram connection. If the gateway hasn't fully initialized, delivery fails.

## Fix
Change `deliver` to `"origin"`:
```json
{ "deliver": "origin" }
```
`origin` routes to the home channel automatically and is more reliable.

## Jobs Fixed (June 16, 2026)
| Job | Old Deliver | New Deliver |
|-----|-------------|-------------|
| fast-quiet-scanner | telegram:8219703246:21243 | origin |
| trading-bot-monitor | telegram:8219703246:21243 | origin |
| daily-heatmap-visual-report | telegram:8219703246:21243 | origin |

## Jobs That Worked (No Change Needed)
- fast-peak-scanner: telegram:8219703246:21243 ok
- trading-bot-scanner: telegram:8219703246:21243 ok
- trading-bot-eod-cleanup: telegram:8219703246:21243 ok
- trade-outcome-tracker: telegram:8219703246:21243 ok

## Lesson
Prefer `deliver: "origin"` over explicit `telegram:chat_id:thread_id`. Use explicit targets only when you need a specific non-home channel AND have verified the gateway is connected.

## Script Sync Pattern
Profile cron jobs with `no_agent: true` + `script: foo.py` look in `profiles/<name>/scripts/`, NOT the main `scripts/` dir. Copy all referenced scripts to each profile's scripts dir.

## hermes-trading Disable (June 16)
All 31 hermes-trading jobs were erroring with "telegram not configured". Disabled all to prevent duplicate execution with cloudforge. Before enabling: verify Telegram gateway is actually connected for that profile.
