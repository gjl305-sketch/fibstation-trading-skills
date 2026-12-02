# Fib Station Native Crash Pattern (pythonw 0xc0000005) — Root Cause & Proof Recipe

## Root cause (PROVEN — do not re-investigate from scratch)

The periodic `faulthandler.dump_traceback_later(120, repeat=True, file=...)`
call in `scripts/windows_fib_station_server.py` **was** the crash. Its timer
thread runs `_Py_DumpTracebackThreads()` **without the GIL**: it walks live
frame chains while other threads mutate/free them, so a healthy multithreaded
process faults at random during a dump. Upstream CPython treats periodic-dump
crashes as accepted-by-design (search CPython issues: "faulthandler
dump_traceback_later segfault frame walk"). Removed in commit `73a4204`;
`faulthandler.enable(file=...)` was **kept** — a fatal handler only runs once
a fault already happened, so it cannot create this failure mode.

Symptom signature: chronic pythonw Event-1000 AVs (several per day, weeks
long) with fault offsets clustered in `python311.dll` (e.g. `0x2664xx` family,
plus secondary clusters), supervisor recovering via the `[dead]` branch,
restarts classifying `unexpected_process_exit`.

## Proof recipe — dump-file autopsy (works without any minidump)

For every crashed PID with a surviving `logs/fib-station-threaddump-<pid>-*.log`:

1. Find the `Windows fatal exception: access violation` line. The fatal header
   is written from the faulting thread's SEH handler, so it lands **at the
   faulting write position** — if it interleaves into an in-progress
   `  File "..."` line, the fault struck **while the periodic dump was
   actively writing**.
2. The last periodic `Timeout (0:02:00)!` section before the fatal must be
   **truncated** (ends mid-frame or right after a bare `Thread 0x...` header,
   gap smaller than that file's median section size). A complete section
   followed by fatal = crash outside a dump; re-examine.
3. **Tick alignment:** crash time minus process start (Event 1000 start-time
   is a hex FILETIME; `FromFileTime` to decode) modulo 120 s. Residuals sit
   near the next tick, drifting upward with re-arm delay; mid-interval
   residuals are explained by boot→arm offset. No other 120 s periodic work
   exists in the process.
4. **Offset closure across builds:** the same RVA region appearing in two
   different interpreter builds (different PE timestamps, shifted base) means
   one function inside interpreter core, not an extension.
5. Corroborate with upstream CPython issue reports before accusing anything.

A `File "...", line ???` entry inside a dump section is direct evidence of a
frame read while being mutated (addr2line failed on a live code object).

## Suspects CLEARED (do not re-bisect)

- **protobuf `upb`:** `PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python` has been
  forced since the moomoo era; crashes continued.
- **moomoo SDK / OpenD:** stream gated off, OpenD dead; crashes continued.
- **Any `.pyd`:** WER `LoadedModule[]` lists show 70+ extensions loaded
  (pandas/numpy/pydantic/simplejson/websockets speedups/stdlib); the faulting
  module is always `python311.dll` itself. Heap-corruption-by-extension
  downgraded to unlikely (still the fallback hypothesis only if AVs recur
  *after* the periodic dump is gone and land OUTSIDE any dump write).
- Reinstalling the interpreter: uv's `python` and `python-clean` DLLs can be
  bit-identical; reinstall changes nothing.

## Triage commands (read-only)

```bash
# Event 1000 timeline — faulting path/offsets/hex PID/start-time
# (write the PowerShell to a .ps1 file; inline PS in terminal() loses $_ to bash)
powershell -NoProfile -ExecutionPolicy Bypass -File triage_av.ps1
#   parse: Faulting application path, module time stamp, Fault offset,
#   Faulting process id (HEX -> int), application start time (hex FILETIME)

# Hex PID attribution: match decoded PID against logs/fib-station-exit.log
# startup records (kind=startup, pid, at) BEFORE blaming the server —
# crash_recovery --watch and script crons are pythonw too and look identical.

# WER ReportArchive .wer files: bucket per offset-cluster, LoadedModule[]
# list, and AppSessionGuid's FIRST hex group = crashing PID.
# C:\ProgramData\Microsoft\Windows\WER\ReportArchive\AppCrash_pythonw.exe_*
```

## Arming a native minidump (only needed if AVs recur)

faulthandler only captures **Python** stacks; a native C stack needs WER.
HKLM is denied without elevation — use the per-user key (works no-admin):

```
reg add "HKCU\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\pythonw.exe" /v DumpFolder /t REG_EXPAND_SZ /d "<log dir>\minidumps" /f
reg add "HKCU\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\pythonw.exe" /v DumpType /t REG_DWORD /d 2 /f
reg add "HKCU\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\pythonw.exe" /v DumpCount /t REG_DWORD /d 10 /f
```

Next-crash evidence to collect, in order: (1) dump-file autopsy above (is it
still a dump-time AV?), (2) Event 1000 offset — same `0x266xxx` family or a
new site, (3) native minidump stack if captured. An AV landing OUTSIDE any
dump write with a NEW offset = genuinely new failure mode; go to the minidump.

## Standing rules

- Supervisor is the **recoverer** here (`[dead] ... relaunching`), never the
  killer — kill loops are the separate wedge pattern (see
  `health-starvation-wedge-kill-loop.md`).
- `MAX_RESTARTS` is **4** (log prints `attempt N/4`); older notes saying 2 are
  stale. Parking still clears via `logs/fib-supervisor.state.json`.
- Attribution always decodes the hex `Faulting process id` first.
- Do not couple crash work to interpreter reinstalls or migrations — the
  process's own artifacts (dump files, Event 1000, WER) are the evidence.

## Related
- `scripts/windows_fib_station_server.py` — `_start_thread_dump_watchdog`
  (fatal-only faulthandler; periodic dump deliberately absent, comment cites
  the evidence)
- `scripts/fib-supervisor.ps1` — `[dead]`/`[wedged]`/`[grace]` branches,
  `attempt N/4` budget
- `references/health-starvation-wedge-kill-loop.md` — the OTHER failure mode
  (GIL-starvation kill loop) and its discriminator
