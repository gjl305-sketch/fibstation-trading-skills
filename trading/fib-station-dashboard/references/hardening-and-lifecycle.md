# Fib Station Hardening & Worker Lifecycle

Validated repairs for the recurring park-loop failure class and Worker-desk diagnostics.

## 1. Thread-exhaustion park loop — two validated patches

Mechanism: `websockets` sync client defaults (`ping_timeout=20s`, `close_timeout=10s`)
leave a dead peer's keepalive thread blocked in `join()`; a threaddump at the fatal
wedge showed 197 threads early, and a later full crash dump (2026-09-06) showed
~1,500 threads: ~350 HTTP request threads stuck in `socket.readinto`, ~500 WS
`get_next_frame`/`recv_events`, ~300 `_wait_for_tstate_lock`. `/api/health` (15s
timeout) starves → supervisor reads "wedged" → kill-loop → PARK.

The Worker WS error text to grep for is
`ConnectionClosedError: sent 1011 (internal error) keepalive ping timeout; no
close frame received` on `worker_ingress[acctN-alpaca]` — each occurrence is one
leaked connection. Supervisor auto-captures a threaddump at the kill moment
(`logs/fib-station-threaddump-<pid>-*.log`); classify top-of-stack frames
`("File .. sock readinto / websockets get_next_frame / _wait_for_tstate_lock")`
to confirm this leak class fast.

Patch A — `scripts/bridge/advisory/agent_link.py` `_default_connector()`:
```python
return connect(
    uri,
    additional_headers=dict(headers),
    open_timeout=open_timeout,
    ping_interval=15.0,
    ping_timeout=5.0,
    close_timeout=3.0,
)
```
Dead peers are now noticed in one ping cycle and torn down in 3s.

Patch B — `FibStationHTTPServer` (serves the dashboard + chat): ThreadingHTTPServer
spawns one untracked thread per request with NO cap. Bound it:
```python
class FibStationHTTPServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True
    MAX_CONCURRENT_REQUESTS = 96   # ~40 routine, 197 at fatal wedge

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._request_slots = threading.BoundedSemaphore(self.MAX_CONCURRENT_REQUESTS)

    def process_request(self, request, client_address):
        if not self._request_slots.acquire(blocking=False):
            try:
                request.shutdown(socket.SHUT_RDWR); request.close()
            except Exception:
                pass
            self.log_message("Rejected %s: concurrent request cap %d reached",
                             client_address, self.MAX_CONCURRENT_REQUESTS)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._request_slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._request_slots.release()
```

Verify after restart: `(Get-Process -Id <pid>).Threads.Count` — bounded (~36)
vs fatal wedge (~1,500). Health probe: `GET /api/health` must return in <10ms
when idle.

Long-run behavior (observed): with Patch B in place the process survives at a
stable ~36 threads — Patch B stops the wedge (refused requests retried in 20s
by the frontend, so the supervisor stops force-killing), but the WS library
threads bypass the HTTP cap, so the leak itself still exists. It only bites
again when Worker keepalives time out in a burst. Watch the count over an hour:
climbing toward 90+ = leak actively refilling; stable = benign. True fix is to
bound/close WS connection threads (per-connection max-age, explicit `close()`
on the keepalive-timeout catch), not just the HTTP request cap.

## 2. Supervisor PARKED — un-park needs a PROCESS restart

`fib-supervisor.state.json` is read ONLY at supervisor startup
(`Load-SupervisorState`). Editing `parked:false` while the supervisor runs does
NOT un-park — the loop reads the in-memory `$parked` hash. Procedure:
1. Edit `logs/fib-supervisor.state.json`: `restarts:0, parked:false, lastRestartAt:null`
2. Kill the supervisor process and relaunch `fib-supervisor.ps1` (its self-dup-guard
   kills older instances, so a second launch is safe and converges to one).
3. Next 60s cycle relaunches the server: `[dead] port 5000 -> [start] via start-fib-station.ps1`.

## 3. Worker D1 binding-name trap — read wrangler.jsonc, don't assume

Desk D1 database names are NOT uniform:
- alpaca-1: `fib-alpaca-1-db` (id in wrangler.jsonc)
- alpaca-2: `fib-alpaca-2-db`
- alpaca-3: **`trade_db`** (binding in `desks/alpaca-3/cloudflare/wrangler.jsonc`)

Querying `fib-alpaca-3-db` returns "Couldn't find a D1 DB" or empty results and
looks like the worker is dead. Always read the `d1_databases[0].database_name`
from that desk's wrangler.jsonc before running `wrangler d1 execute <name>`.

Worker liveness/behavior diagnostic — per desk:
```
SELECT desk_id, kind, ts FROM desk_scans ORDER BY id DESC LIMIT 10;
SELECT kind, COUNT(*) n, MAX(ts) last_ts FROM desk_scans WHERE ts > datetime('now','-4 hours') GROUP BY kind;
SELECT kind, COUNT(*) n, MAX(ts) last_ts FROM desk_events WHERE desk_id='<desk>' GROUP BY kind;
```
Scan kinds tell the story: `trading_disabled` = worker cycling but gated (weekend
equity clock); `unprotected_positions:<SYMS>` / `protection_missing` events = the
worker sees positions it cannot armor. Equity stops cannot be armed outside
REGULAR session (Alpaca rejects AH stops), so unprotected equity positions
persist all weekend and are armored by the worker at Monday 09:30 ET. Quantify
real risk via the broker API before treating as an emergency:
`GET https://paper-api.alpaca.markets/v2/positions` with the desk's own key pair
(`ALPACA_API_KEY_3` / `ALPACA_SECRET_KEY_3` for alpaca-3). Dust crypto positions
(qty 1e-9, $0 market value) pollute position lists and are untradeable — filter
them before concluding exposure.

## 4. Fib-cron poller per desk — Task Scheduler registration without elevation

Each desk needs its own ALWAYS-ON `fib_cron.py poll --desk=<desk>` process. A
desk with no poller (stale `fib_cron_<desk>.lock`, no `runner_<desk>.log`) is
dark: crypto desk not trading. alpaca-1/2 were registered as
`FibStationCron-alpaca-<n>` tasks; alpaca-3 was never registered.

`scripts/cron/register-fib-cron-desk.ps1` THROWS if the legacy `FibStationCron`
task exists (duplicate-order guard) and requires elevation ("Access is denied").
Non-elevated alternative — Task Scheduler COM API:

```powershell
$svc = New-Object -ComObject Schedule.Service; $svc.Connect()
$root = $svc.GetFolder('\'); $td = $svc.NewTask(0)
$td.Settings.Enabled = $true; $td.Settings.StartWhenAvailable = $true
$td.Settings.DisallowStartIfOnBatteries = $false; $td.Settings.StopIfGoingOnBatteries = $false
$trig = $td.Triggers.Create(9)   # AtLogOn
$trig.UserId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$trig.Repetition.Interval = 'PT30M'; $trig.Repetition.Duration = 'P365D'
$act = $td.Actions.Create(0)
$act.Path = '<repo>\.venv\Scripts\pythonw.exe'
$act.Arguments = '-B "<repo>\scripts\cron\fib_cron.py" poll --desk=alpaca-3'
$act.WorkingDirectory = '<repo>'
$root.RegisterTaskDefinition('FibStationCron-alpaca-3', $td, 6, $null, $null, 0, $null)
```
Pitfalls:
- MSYS backslash-mangles `$env:USERDOMAIN\$env:USERNAME` inside
  `powershell -Command` — write the script to a temp `.ps1` (via Python),
  run with `powershell -File C:/forward/slashes/script.ps1` (forward slashes;
  a Windows backslash path loses its separators through MSYS).
- Use `WindowsIdentity::GetCurrent().Name` for the trigger UserId instead of
  composing from env vars.
- After `Start-ScheduledTask`, `LastTaskResult 267009` = running; a persistent
  poller legitimately stays in that state. Confirm via the child process list,
  not the result code.
- When replacing a hand-launched poller: kill `fib_cron.py poll --desk=<d>`
  processes scoped by command line (`Name -match 'pythonw?\.exe' -and
  CommandLine -match 'fib_cron\.py.*poll --desk=X'`) so the task owns the desk.

## 5. Crypto weekday/weekend ownership

CF desk workers gate EVERY symbol on the US equity clock (`session() === "REGULAR"`
required for `entryPermitted`), so on weekends all scans log `trading_disabled`.
The desk workers cannot trade crypto standalone on weekends — the WORKING crypto
path is the LOCAL `crypto_scalper.py --account <desk>` via fib_cron jobs
(`crypto-ruthless-scalper-*`). Keep all three desk pollers alive; that is what
makes crypto trade on all accounts on Saturday/Sunday.