# Cron Delivery — Always Telegram (2026-08-03)

## Rule
Every trading cron job MUST deliver to `telegram:8219703246`, NOT to `origin`.

## Why
The `origin` setting delivers to the CLI session where the cron was created, which means alerts go nowhere visible. Trading alerts (entries, exits, errors, health watchdog) are only useful if they reach the user. Telegram is the primary async notification channel.

## Fix
```bash
hermes cron update <job_id> --deliver telegram:8219703246
```

## Crons to wire
| Cron | Alert Type |
|------|-----------|
| health-watchdog | Gateway/Fib Station/disk issues |
| ruthless-momentum-scalper | Trade entries/exits/errors |
| moomoo-ruthless-scalper | Moomoo trade entries/exits/errors |
| crypto-ruthless-scalper | Crypto scalps/errors |
| ruthless-eod-flatten | EOD flatten confirmation |
| alpaca-eod-flatten-extended | Extended hours flatten |
| alpaca-position-alert-cycle | Position alerts every minute |
| alpaca-performance-review | Daily performance summary |

## Detection
`cronjob list` → check `deliver` field. If `origin`, update to Telegram.
