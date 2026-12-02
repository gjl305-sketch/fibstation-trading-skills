# Health-Starvation Wedge → Supervisor Kill Loop

A supervised local service "keeps crashing". Two completely different failures
produce that headline, and the supervisor log line tells them apart BEFORE any
deeper diagnosis.

## The discriminator: read the supervisor log line first

| Log line | Meaning | Who kills | Diagnosis path |
|---|---|---|---|
| `[wedged] unhealthy but N process(es) alive for 3 cycles - killing` | Process ALIVE; `/api/health` timed out (15 s) on `WEDGE_GRACE` consecutive probes | Supervisor force-kill | In-process work is starving the event loop / GIL. NOT a crash. Audit heavy periodic jobs. |
| `[dead] port X unhealthy, no process - relaunching` | Process actually exited | nobody (self-exit) | Windows Application log Event 1000 (native crash) or `fib-station-server.err.log` traceback. Supervisor is the *recoverer*, not the killer. |
| `[grace] unhealthy, process alive (cycle k/3)` | One failed probe; boot or transient stall | — | Only 3 **consecutive** failures kill; a later `[ok]` resets the counter. |

Never report a wedge loop as a crash loop or vice versa: the kill agent differs
and the fixes are unrelated. A restart-loop that follows every boot means the
restart itself re-triggers the cause (the heavy job runs at boot too).

## Prove the wedge live — the dump file never had it

Do not use Fib Station's threaddump file for hang evidence. Its old periodic
faulthandler dumps (120 s) both missed short windows and — once proven to be
the native-AV root cause — were removed entirely; the file now records only
fatal faults (see `fib-station-native-crash-pattern-2026-08-24.md`). A 15-20
s starvation window falls between any periodic sample anyway, and
idle-looking stacks will mislead you into "everything looks healthy".

Capture AT failure time:

1. `python -m pip install py-spy` → `py-spy.exe` lands on PATH via the active venv.
2. Write the probe as a scratch `.py` file (never inline `python -c` with
   multiline code — shell quoting eats it; never inline PowerShell in
   `terminal()` — bash eats `$_`):
   - GET the health endpoint every 15 s with a short timeout;
   - when latency crosses the threshold, immediately run
     `py-spy dump --pid <pid>` **and** `py-spy dump --pid <pid> --native`;
   - resolve the listener PID from `netstat -ano` **inside** the script — the
     PID changes across restarts.
3. What the dump proves:
   - a daemon thread sitting inside the heavy job (`json.loads` over a
     multi-hundred-MB file, gzip re-encode, full-file string scans);
   - `MainThread` stuck in `Thread.start()` inside the accept loop → handler
     threads cannot spawn, so connections complete the TCP handshake (port
     stays `LISTENING`) but are never served — probes time out while the
     process looks perfectly alive.

## Root-cause class: the heavy periodic job

A maintenance/EOD job registered with `interval_seconds=N` that re-does
O(hundreds of MB) of parse+compress work on **every** tick — and also runs
once at boot, because jobs register with `last_run_at = None` and are
immediately due. Each run seizes the GIL for minutes; every HTTP probe fails
during the run; three failed probes = supervisor kill; restart = job runs
again at boot = loop.

When a wedge is suspected: list the daemon `register(...)` calls in the server
source and `ls -la` the files each job reads. "Idempotent by content" jobs are
the usual offenders — idempotence describes the *output*, not the cost of
re-deriving it.

## Smallest repair that preserves behavior: artifact-freshness gate

If the job's output is content-idempotent, skip when fresh:

- Gate key: `min(mtime of every output artifact) >= mtime of source`.
  Use the **oldest** artifact — writers emit artifacts in sequence, so a run
  killed between writes leaves the last artifact stale and the unit must be
  re-done.
- Missing artifact → due. Missing source with artifacts present → fresh.
- Work only the stale units, not the whole set.
- Return an explicit `already_archived`/`skipped` reason so the next
  diagnosis is instant.

Regression test shape: run → assert skipped + artifact mtime byte-identical →
append a source record → assert it runs again.

## Proof of recovery — a green boot is not proof

- Health probe loop for ≥2× the job's interval (20 min for a 300 s job):
  report ok/fail counts, latency min/avg/max, PIDs seen.
- Supervisor log delta over the window must contain only `[alive]`/`[ok]` —
  zero `[grace]`/`[wedged]`/`[dead]`.
- Confirm the heavy job actually skipped: its output directory mtime must not
  move across a tick.
- Run the full targeted test suite, not just the new test.
- Explain every PID change honestly: an Event-1000 native crash mid-window
  recovered via `[dead]` is by-design recovery, a separate pre-existing issue
  (see `fib-station-native-crash-pattern-2026-08-24.md`), not a regression of
  the wedge fix.
- Dry-run gate changes against the real store with the heavy work function
  **stubbed** — running the real job from your own interpreter risks racing
  the live server's writes to the same artifacts.

## Other standing pitfalls

- A scheduled task showing state `Ready` proves nothing about who owns
  restarts — a persistent supervisor process does. Map live processes, not
  task states.
- Taskkill-kill evidence: if the supervisor log has no `[stop] killing` line
  for a dead PID, nobody in the supervisor chain killed it — check Event 1000.
