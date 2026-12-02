# `hermes send` Timeout in Cron (2026-07-13 Confirmation)

## Issue
`hermes send --to telegram:CHAT_ID` **times out in cron context** even with explicit chat_id (tried 2026-07-13 premarket alert job).

## Evidence
- Cron job: `premarket-momentum-alerts` (*/5 4-9 * * 1-5)
- Command: `hermes send --to telegram:8219703246 "message"`
- Result: Exit code 124 (timeout after 20s), repeated 3x
- Fallback: Direct `urllib` to Bot API succeeded in <3s

## Root Cause (Confirmed)
Cron environment lacks gateway connection → `hermes send` triggers plugin discovery → hits `agent.log` lock contention with running gateway → hangs.

The June 30, 2026 update claiming "hermes send works in cron with explicit chat_id" was **true for interactive sessions** but **false for detached cron jobs**.

## Solution
**Use direct Bot API (`urllib`) for cron deliveries** — no gateway, no discovery, no locks.

See `references/python-urllib-telegram-pattern.md` for working pattern.

## When `hermes send` IS Safe
- Interactive terminal with gateway running
- Scheduled delivery via `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` (built-in, text-only)

## When `hermes send` FAILS
- Detached cron jobs (Task Scheduler, cron, systemd timers)
- Any context without gateway process access