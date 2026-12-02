# Port 5000 "down" = fills-walk wedge, not a dead server (2026-09-19)

Symptom: `/api/health` times out or refuses while `netstat` still shows 5000
LISTENING, `logs/crash_recovery.log` logs `fib-station DOWN — launching` every
minute, and several `windows_fib_station_server.py` processes exist.

Diagnose in this order — do NOT restart first, you only add contenders:

1. `wmic process where "name like '%pythonw%'" get processid,commandline | grep windows_fib_station_server`
   — count instances. More than one launcher/child pair means a relaunch race.
2. Newest `logs/fib-station-threaddump-<pid>-*.log`: `grep -c '^Thread 0x'` for
   the thread count, then look for threads stopped in
   `trade_history._walk_alpaca_fills` -> `broker_adapters._req` -> `ssl.py read`.
3. `/api/health` `process.threads`: >150 together with 100+ `CLOSE_WAIT` on 5000
   means the thread/socket pile-up **is** the outage.

Cause: every dashboard poll used to spawn its own 180-day Alpaca fills walk with
no bound on the page sum; handler threads block in a socket read that cannot be
interrupted, health stops answering, the supervisor reads the wedge as death,
kills, restarts, and the next burst repeats. `crash_recovery` then launches
duplicate instances into the still-bound port -> `OSError: [WinError 10048]` and
minutes with no healthy owner.

Fix (main 46d08f3, 2026-09-19): `trade_history._FILLS_DEADLINE_S` (60s) wall-clock
ceiling per walk, enforced between pages and through an outer daemon-thread join;
cached SSL context in `broker_adapters` (verification stays on);
`_FILLS_MERGE_INFLIGHT` (one merge per broker) plus `FIB_FILLS_SUPPLEMENT_BUDGET_S`
(180s) startup-backfill budget in the server; `crash_recovery._port_still_bound()`
refuses to relaunch while the port is still held.

Recovery when already wedged: stop `crash_recovery --watch` FIRST, kill every
server process (PowerShell `Stop-Process -Id n -Force`; `taskkill //PID` parses
wrong under MSYS), confirm no 5000 listener, run
`start-fib-station.ps1 -NoBrowser`, then relaunch `crash_recovery.py --watch`.
Never pipe that launcher through `| tail` — the child inherits the pipe and the
call hangs until timeout even though the server started fine.

Live check that proves the fix (real broker, no mocks): six concurrent
`/api/data/trade-history?broker=alpaca&start=<~2 week window>` with the advisory
token header -> all 200 in <0.7s, `/api/health` 0.08-0.14s throughout, threads
49 -> 52, same pid (no restart). Use a BOUNDED date window: an unbounded or
180-day window rebuilds the wedge instead of testing it (abandoned walk threads
cannot be interrupted, they only drain).
