# Multi-Account Cron Cascade + Safe Cleanup

## Rule: separate crons per account, CASCADE not PARALLEL
Every trading account needs its OWN cron job / daemon entry. But they MUST NOT
run in parallel — same account hit twice in one tick double-buys the same
symbol and double-counts `daily_stats.trades`. Run the account jobs in a
cascade (one at a time, sequentially) inside a single scheduler process.

- One `poll` daemon that iterates jobs sequentially (e.g. a single
  `fib_cron.py poll` loop) satisfies "one at a time".
- Verify a poller is a SINGLE logical process before assuming duplication:
  on Windows a `.venv\pythonw.exe` launcher shim + the uv-managed interpreter
  appear as TWO `pythonw.exe` rows for ONE poller (parent→child chain). Do not
  kill one to "dedupe" — that kills the live daemon. Confirm with the
  ParentProcessId chain before acting.

## Safe-delete on a LIVE trading box (never blind `rm`)
When cleaning "old trading scripts / stale crons / stale daemons":

1. **Build the reference map first.** For every enabled cron job, resolve
   `script=<name>` + `workdir=` to a full path and check the file exists. Only
   files NOT referenced by any live cron are safe candidates. Also scan the
   live server (`windows_fib_station_server.py`) + each live cron script for
   local `import` statements — a module can be "unreferenced by cron" yet still
   imported (e.g. `premarket_moomoo` and `decision_log`) and thus live.
2. **Identify the LIVE DRIVER before removing stale jobs.** The old gateway
   crons are often what is actually executing trades. If you delete them, you
   MUST bring the replacement (e.g. `fib_cron.py poll`) online first, or the
   whole stack goes dark. Deleting stale scheduler entries without a live
   replacement = silent trading outage.
3. **Archive, don't `rm`.** Move files/dirs to a dated
   `archive_cleanup_YYYYMMDD/` folder (matching the repo's existing
   `archive_unused_scripts_*` convention) rather than hard-deleting. Keep the
   canonical script dir untouched. Preserve a `jobs.json.bak-<date>` before
   editing cron JSON.
4. **Verify after.** Recompile the survivor scripts, confirm the live server
   health endpoint returns ok, confirm the daemon is alive, and confirm no
   "critical live file" is missing.

## Windows persistence gap
A manually-started background `fib_cron.py poll` daemon is NOT a Windows
Scheduled Task — it does not survive reboot. The `.vbs` startup launcher often
only starts the server, not the cron poll. To make the cascade survive reboots,
register a Scheduled Task (elevated) or extend the startup `.vbs`. Check:
`schtasks /query /fo csv | findstr FibStation`.
