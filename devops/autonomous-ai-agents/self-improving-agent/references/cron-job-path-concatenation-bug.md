# Cron Job Path Concatenation Bug — Pattern & Fix

## The Bug
When a cron job is created with a full Windows path in the `prompt` field (e.g. `python C:\Users\germi\AppData\Local\hermes\scripts\foobar.py`), the Hermes scheduler appears to prepend the working directory, resulting in:
```
C:\Users\germi\AppData\Local\hermes\scripts\C:\Users\germi\AppData\Local\hermes\scripts\foobar.py
```
Error: `can't open file '...\\scripts\\UsersgermiAppDataLocalhermesscriptsfoobar.py'`

## Root Cause
The cron job execution logic concatenates the working directory with the command in the prompt when the command contains a full path. The `workdir` field exists but is optional; if omitted, the scheduler seems to use the cron working directory as a prefix.

## Affected Jobs (Fixed 2026-06-08)
| Job ID | Name | Script |
|--------|------|--------|
| fac570acc57e | crypto-stop-monitor-1min | crypto-stop-monitor.py |
| 443c82a5bd43 | options-speculative-scan | options-speculative-scanner.py |
| 576349a97f45 | fast-crypto-scanner | fast-crypto-scanner.py |
| 6e1051b1fbdb | crypto-movers-24-7 | crypto-movers-scanner.py |
| 58ec63f58cf5 | crypto-trading-bot-scanner | crypto-trading-bot-scanner.py |

## Fix Pattern
Always use `workdir` + relative script name:

```json
{
  "job_id": "fac570acc57e",
  "prompt": "Run the crypto stop monitor. Execute: python crypto-stop-monitor.py",
  "workdir": "C:\\Users\\germi\\AppData\\Local\\hermes\\scripts"
}
```

**Do NOT** put full paths in `prompt`. Put the directory in `workdir`, script name only in `prompt`.

## Verification
After fix, job runs successfully:
```
last_run_at: "2026-06-08T21:37:16.948055-05:00"
last_status: "ok"
last_delivery_error: null
```

## Prevention
When creating/updating cron jobs via `cronjob create` or `cronjob update`:
1. Always specify `workdir` if script lives in a specific directory
2. Use only the script filename in `prompt` (no path prefix)
3. Verify with one `cronjob run <id>` after creation