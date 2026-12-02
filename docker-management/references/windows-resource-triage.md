# Windows host resource triage (Hermes terminal = bash)

Answers "what's running up my resources?" with numbers instead of Task Manager rows.

## Rules that cost time

- `Get-Process`'s `CPU` property is cumulative CPU-**seconds since start**. Sorting by it names the oldest process, not the busy one. Use `Get-Counter` with two samples for real load.
- `Get-Counter`'s `InstanceName` is the image name, so three `hermes` rows are indistinguishable. To pin the offender use the per-PID delta in the next section.
- Docker Desktop on Windows is one WSL2 VM. Every container's memory is charged to a single `vmmem` process. Host RAM pressure is usually `vmmem` + Chrome, and the container that matters is only visible via `docker stats`.
- The Hermes `terminal` runs bash. Inside double quotes bash eats `$_`, `$.Name`, `$(...)` and turns them into `/c/Users/<user>...` paths, so inline PowerShell dies with `Missing ')' in method call`. Always write a `.ps1` and run it with `-File`.
- Strip null bytes when `wsl.exe -l -v` output comes back UTF-16: pipe through `| tr -d '\000'`.
- Do not `grep -r` the `~/AppData/Local/hermes` tree to answer a config question — it is big enough to blow a 120 s timeout. Read the named file (`config.yaml`, `.env`) directly.

## Script: full snapshot

Write to `$LOCALAPPDATA/hermes/cache/scratch/res.ps1`, then
`powershell -NoProfile -ExecutionPolicy Bypass -File "C:/Users/<user>/AppData/Local/hermes/cache/scratch/res.ps1" | tr -d '\000'`.

```powershell
$os = Get-CimInstance Win32_OperatingSystem
"RAM used MB: {0} / total MB: {1}" -f [int](($os.TotalVisibleMemorySize-$os.FreePhysicalMemory)/1KB), [int]($os.TotalVisibleMemorySize/1KB)
(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average | ForEach-Object { "CPU load %: $_" }

Get-Process | Sort-Object -Descending WS | Select-Object -First 18 @{n='Name';e={$_.Name}},Id,@{n='MEM_MB';e={[int]($_.WS/1MB)}},@{n='CPU_s';e={[math]::Round($_.CPU,1)}} | Format-Table -AutoSize | Out-String -Width 100

# Current CPU %, not lifetime CPU seconds
$s = Get-Counter '\Process(*)\%% Processor Time' -SampleInterval 3 -MaxSamples 2
$s[-1].CounterSamples | Where-Object { $_.InstanceName -notin @('_total','idle') } |
  Sort-Object CookedValue -Descending | Select-Object -First 12 InstanceName,@{n='CPU%';e={[math]::Round($_.CookedValue,1)}} |
  Format-Table -AutoSize | Out-String -Width 100
```

Note: inside a `-Command` string from bash, escape `%` as `%%`; in a `.ps1` file plain `%` is correct.

## Script: per-PID CPU (names the actual offender)

```powershell
$a = Get-Process | Select-Object Id,Name,CPU
Start-Sleep -Seconds 5
$b = Get-Process | Select-Object Id,Name,CPU
$b | ForEach-Object {
  $prev = $a | Where-Object Id -eq $_.Id | Select-Object -First 1
  if ($prev -and $null -ne $prev.CPU -and $null -ne $_.CPU) {
    $d = $_.CPU - $prev.CPU
    if ($d -gt 0.6) { [pscustomobject]@{ PID=$_.Id; Name=$_.Name; 'CPU%_approx'=[math]::Round($d/5*100,1) } }
  }
} | Sort-Object 'CPU%_approx' -Descending | Select-Object -First 10 | Format-Table -AutoSize
```

Expect your own sampler (`powershell`) in the list — ignore it. The gateway `python -m hermes_cli.main gateway run` also spikes from your own tool calls; sample at a quiet moment before accusing it.

## Group totals (a dozen chrome/Hermes procs individually look small)

```powershell
foreach ($n in 'chrome','Hermes','ChatGPT','python','MsMpEng') {
  $p = Get-Process $n -ErrorAction SilentlyContinue
  if ($p) { "{0}: {1} procs, {2} MB" -f $n, $p.Count, [int](($p | Measure-Object WS -Sum).Sum/1MB) }
}
```

## Reading the result

- `vmmem` = Docker VM total → break it down with `docker stats --no-stream`, then `wsl.exe -d docker-desktop -e sh -c "top -b -n1"`.
- A container at `Up 10-15 seconds` when the stack is hours/days old is crash-looping: `docker logs --tail 20` shows the missing dependency. Start the dependency; don't stop the app.
- `memory compression` at 20%+ CPU is a symptom of RAM pressure, not a cause. Do not chase it.

## Structural fix: cap the WSL2 VM

WSL2 claims up to ~50% of host RAM and never returns it by default. On an 8 GB machine with Docker that is the whole story — reclaiming containers gives back megabytes while the VM ceiling stays at 4 GB. `~/.wslconfig`:

```ini
[wsl2]
memory=2560MB
autoMemoryReclaim=gradual
swap=2GB
```

Requires `wsl --shutdown` (bounces Docker Desktop and every container; `unless-stopped` ones return by themselves). Propose it as a separate one-time step — do not fold it into a container cleanup the user did not ask to restart.

## Reporting the cleanup

Lead with a before/after table of the metric the user actually named (`free RAM`, `vmmem`, container count), then what is left and why it is not a leak. A stopped-container count with no measured delta is not an answer.
