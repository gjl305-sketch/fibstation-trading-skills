# TDD Pitfalls — Windows + Config-Edit Scenarios

## Pitfall: Config Edit Without Service Restart Verification

**Symptom**: Edit `config.yaml` (or any service config), declare GREEN, but the service is still running with old config.

**Root cause**: The gateway (or any long-lived process) reads config at **startup**, not per-request. Editing the file has no effect until restart.

**Detection**: After config edit, check:
```bash
# Did the process PID change?
ps aux | grep python | grep -v grep

# Is the port still held by the old PID?
netstat -ano | grep :PORT

# Did the service log show a reload?
tail -5 /path/to/service.log
```

**Fix**: After EVERY config edit that affects a running service:
1. Stop the service (`cmd.exe //c "schtasks /End /TN TaskName"` on Windows)
2. Wait 2-3s
3. Start the service (`cmd.exe //c "schtasks /Run /TN TaskName"`)
4. Verify PID changed
5. Verify service responds (`curl http://localhost:PORT/health`)
6. ONLY THEN declare GREEN

**This session**: `config.yaml` `base_url` changed from `moa://local` → `http://localhost:8787/v1`, but gateway never restarted. Headroom proxy showed `requests_compressed: 0` because traffic still bypassed it.

---

## Pitfall: Windows PowerShell cmdlets May Not Exist

**Symptom**: `Restart-ScheduledTask`, `Get-ScheduledTask -Name`, etc. fail with `CommandNotFoundException` or `ParameterBindingException`.

**Root cause**: These cmdlets require the `ScheduledTasks` module which may not be available on all Windows versions (especially home editions).

**Fix**: Use `schtasks.exe` via `cmd.exe //c` — universally available.
```bash
# DON'T:
powershell -Command "Restart-ScheduledTask -TaskName 'Hermes_Gateway'"

# DO:
cmd.exe //c "schtasks /End /TN Hermes_Gateway"
cmd.exe //c "schtasks /Run /TN Hermes_Gateway"
```

---

## Pitfall: "Test Passes in My Head"

**Symptom**: Write code, immediately declare GREEN without running the test.

**Rule**: If you didn't see the test fail, you don't know if it tests the right thing.

**Fix**: Screenshot or paste the ACTUAL test output showing:
- `FAILED` (RED phase)
- Then `PASSED` (GREEN phase)

---

## Pitfall: Fixing the Wrong Layer

**Example**: Headroom proxy compression not working. Three layers:
1. `config.yaml` — tells gateway where to send requests
2. Gateway process — must be restarted to pick up `config.yaml` changes
3. Headroom Docker container — must be running (`docker ps | grep headroom`)

**Fix**: Draw the full request chain. Know which process reads which file. Verify each link.

**This session**: `config.yaml` was fixed but gateway never restarted → link 2 was broken.

---

## Verification Checklist for Config-Edit TDD

- [ ] Config file changed on disk (`grep` the new value)
- [ ] Service process restarted (PID changed)
- [ ] Service health endpoint responds (`/health` or `/stats`)
- [ ] Actual functionality works (e.g., Headroom `requests_compressed > 0`)
- [ ] No stale processes holding ports (`netstat -ano | grep :PORT`)
