# Fib Station Per-Desk Cron Registration + PowerShell Encoding Pitfall (2026-08-09)

Covers two reusable things that came out of migrating Fib Station from the legacy
single `FibStationCron` task to one independent poll daemon per desk:
1. The elevated Windows Task Scheduler registration workflow (UAC from a non-elevated shell).
2. A non-obvious Windows PowerShell **parse failure** caused by UTF-8-without-BOM,
   which broke the register script until diagnosed.

## The 3 per-desk tasks

The per-desk model gives each desk its own always-on poll daemon so they can't race on
the same `runner_state_<desk>.json` / `runner_<desk>.log` (fib_cron.py's `--desk` filter
keeps state files separate).

| Task | Desk script action |
|------|--------------------|
| `FibStationCron-alpaca-1` | `fib_cron.py poll --desk=alpaca-1` |
| `FibStationCron-alpaca-2` | `fib_cron.py poll --desk=alpaca-2` |
| `FibStationCron-moomoo`   | `fib_cron.py poll --desk=moomoo` |

Each registers with `New-ScheduledTaskAction -Execute <repo>/.venv/Scripts/pythonw.exe
-Argument "-B <fib_cron.py> poll --desk=<desk>"`, triggers = AtLogOn + every-30-min
repeat (self-healing), `-User <username> -RunLevel Highest`.

**Prerequisite / guard:** the per-desk register script `register-fib-cron-desk.ps1`
refuses to run while the legacy `FibStationCron` task still exists (duplicate orders —
same script, same account, run twice every tick). Retire it first:
`Unregister-ScheduledTask -TaskName 'FibStationCron' -Confirm:$false`.

## Registering all desks from a NON-elevated shell (MSYS bash)

The desk register script requires `-RunLevel Highest`, so it must run elevated. From a
normal bash shell (elevation check returns `False`) you cannot call it directly. Use a
single elevated wrapper so there is only **one** UAC prompt for all three desks:

`register-all-desks.ps1` calls `register-fib-cron-desk.ps1 -Desk <desk>` for each of
`alpaca-1`, `alpaca-2`, `moomoo`, tees output to a log, then lists the resulting tasks.

Launch it elevated with `-Wait` (blocks until the UAC-elevated process finishes):

```bash
powershell -NoProfile -Command "Start-Process -FilePath powershell -Verb RunAs -Wait \
  -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File', \
  'C:\...\scripts\cron\register-all-desks.ps1'"
```

A UAC prompt appears — the user must approve it. Then verify with a live query, not the
wrapper's echo:

```powershell
Get-ScheduledTask | Where-Object { $_.TaskName -like 'FibStationCron*' } |
    Select-Object TaskName, State | Format-Table -AutoSize
# Expect: FibStationCron-alpaca-1/alpaca-2/moomoo, all State=Ready
```

Do NOT trust the wrapper exit code (`Start-Process ... -Wait` returns the *launcher's*
code, which is 0 even if every inner registration failed). Read the log + query the tasks.

## The PowerShell UTF-8-without-BOM parse bug (crown jewel)

**Symptom:** a `.ps1` file that looks perfectly balanced fails to parse with:
```
ERR ln 60 col 115: The string is missing the terminator: ".
ERR ln 55 col 9 : Missing closing '}' in statement block or type definition.
```
Yet every line has an even number of `"`, `awk` says quotes are balanced, there are no
smart quotes, and no BOM. The `Write-Host`/`Write-Error` strings that appear benign are
where the parser finally gives up.

**Why this happens:** Windows PowerShell 5.1 reads a script **without a BOM as the ANSI
codepage (cp1252)**, not UTF-8. A UTF-8 em-dash `—` is bytes `E2 80 94`. cp1252 decodes
byte `0x94` as the right double-quotation-mark `”` (U+201D). PowerShell **normalizes
smart quotes to ordinary quotes**, so inside a double-quoted string that one byte
becomes a real `"`, closing the string early. The string's true terminator then opens a
new string that never closes → `string is missing the terminator`, reported at the *next*
clean line (not the actual culprit line 56). It is hard to spot because the file looks
clean in any UTF-8-aware editor.

Any `.ps1` with a non-ASCII character (em-dash `—`, curly apostrophe `’`, `≠`, `…`) is
vulnerable when saved without a BOM.

**Fix:** prepend a UTF-8 BOM (`EF BB BF`) so PowerShell 5.1 decodes the multi-byte
characters correctly in the first place:

```bash
cp file.ps1 file.ps1.noBOM.bak                       # preservation first
printf '\xef\xbb\xbf' > _tmp && cat file.ps1 >> _tmp && mv _tmp file.ps1
# verify BOM + parse:
head -c 3 file.ps1 | xxd                              # expect efbb bf
powershell -NoProfile -ExecutionPolicy Bypass -File ./_parse_check.ps1   # PARSE OK
```

**Diagnosis recipe (isolate the real error):** the built-in parser tells you the true
fail line/text:

```powershell
$e = $null
$t = [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$null, [ref]$e)
foreach ($err in $e) { "$($err.Extent.StartLineNumber): $($err.Message)  text=$($err.Extent.Text)" }
```

**General rule for any `.ps1` you create or edit on Windows:** keep non-ASCII out of
script files, or if you must include it, save with a UTF-8 BOM. The cheapest habit: use
ASCII `--`, `->`, `...` in comments/strings instead of `—`/`→`/`…`.

## Artifacts kept (append-only / preservation policy)
- `register-fib-cron-desk.ps1.noBOM.bak` — original pre-BOM file preserved.
- `register-all-desks.ps1` + `register-all-desks.out.log` — reusable one-shot elevated wrapper + run log.
