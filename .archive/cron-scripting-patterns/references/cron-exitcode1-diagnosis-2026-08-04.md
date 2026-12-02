# Cron Exit-Code-1 Diagnosis — 2026-08-04 (Two Interleaved Failures)

Two `hermes-trading` crons failed every tick with exit code 1 and truncated stderr. Three distinct root causes were hit during the session; this doc captures all of them and the verification recipe.

## Job 1: `ruthless-momentum-scalper` (`2355e891593a`)

### Failure A — `UnboundLocalError: equity` (script-level)

```
UnboundLocalError: cannot access local variable 'equity' where it is not
associated with a value
  line 673 in execute_cycle()
```

**Root cause:** the cycle-start log ran *before* `equity` was fetched:
```python
# line 673 — equity not yet assigned (assigned at line 680)
log_decision(SCAN_ID, "_scan", "scan", f'cycle start | equity={equity:.2f}', ...)
```

**Fix:** dropped the late local from the early log:
```python
log_decision(SCAN_ID, "_scan", "scan", f'cycle start (fetching equity...)')
```

**Copy gotcha:** the profile copy (`profiles/hermes-trading/scripts/`) had the bug; the `hermes/scripts/` and desktop-repo copies assign `equity` at line 589 *before* the log, so they were already correct. After the fix the canonical file was synced to all three (1165 lines in each).

### Failure B — `RuntimeError: config drifted` (inference-guard, appeared AFTER fixing A)

After A was fixed, `cron job run` still reported `Ran now: failed`. Re-reading the fresh output file revealed:

```
RuntimeError: Skipped to prevent unintended spend: global inference config
drifted since this job was created (provider 'xiaomi' -> 'openrouter'; model
'nvidia/nemotron-3-ultra-550b-a55b:free' -> 'openrouter/free'), and this job is
unpinned. No inference call was made.
```

**Root cause:** the job was created `no_agent=False` (LLM-driven). Every tick the scheduler spins up an agent and validates `provider_snapshot`/`model_snapshot` against the current global config. The provider had moved `xiaomi → openrouter`, so every tick hard-aborted **before the script ran**. Pinning the model (`cron edit --model ... --provider ...`) is a band-aid — the next drift kills it again.

**Durable fix:** `no_agent=True` — the scheduler runs the script directly via subprocess; no agent, no inference call, no drift check, zero provider/model dependency:
```
hermes cron edit 2355e891593a --profile hermes-trading \
  --no-agent --script "ruthless-momentum-scalper.py" \
  --workdir "C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23"
```

**Cred decoupling:** the no_agent subprocess does *not* inherit env vars, so `load_alpaca_creds()` was patched to read the repo-local `.env` from disk (env → `.env` walking CWD/script/repo-root → `~\AppData\Local\hermes\config.yaml` last-resort). See `references/no-agent-credentials.md` Pattern 4.

## Job 2: `alpaca-position-alert-cycle` (`440875b2d7e8`)

### Failure — dispatcher points at non-existent file

```
<profile> position-alert-cycle dispatch error: <root>/scripts/paper_position_alert_loop.py
```

**Root cause:** the thin dispatcher (`position-alert-cycle.py`, 114 lines) mapped `role == "position-alert-cycle"` to `root/scripts/paper_position_alert_loop.py` — a file that **never existed**. `FileNotFoundError` was caught by the blanket `except Exception`, re-wrapped as `dispatch error: ...`, and truncated by the scheduler's stderr cap — hiding the real missing filename. The actual worker is `hermes/scripts/position-alert-cycle.py` (42 lines).

**Fix:**
```python
# line 53
- str(root / "scripts" / "paper_position_alert_loop.py"),
+ str(root / "scripts" / "position-alert-cycle.py"),
```
Also converted this job to `--no-agent` (same drift-guard rationale).

### Collateral damage during diagnosis

While chasing Failure-2 I clobbered `hermes/scripts/position-alert-cycle.py` (42-line worker) with a 114-line dispatcher copy. Restored from `trading-system-overhaul-2026-07-23/scripts/position-alert-cycle.py` (42 lines, verified intact).

**Prevention checklist for any dispatcher:**
- [ ] every `role → script` mapping resolves to an *existing* file at that path
- [ ] no dispatcher/worker naming collision (both `position-alert-cycle.py` as dispatcher *and* worker under different dirs)
- [ ] after editing, force-run the job and confirm `Mode: no_agent (script)` + non-truncated output

## Verification recipe (reusable)

1. **Truncated cron stderr lies — capture the full traceback first:**
   ```bash
   cd <profile>/scripts
   "<venv>/python.exe" -B ruthless-momentum-scalper.py 2>&1 | head -40
   ```
2. **Check the cron output file, not just the Telegram truncation** — the scheduler writes a full markdown log to `cron/output/<job_id>/<timestamp>.md` including the real `## Error` block.
3. **Inspect job config** before assuming the script is the problem:
   ```python
   cronjob(action="list")  # check 'no_agent', 'script', 'workdir', 'model_snapshot'
   ```
4. **Convert trading crons to `--no-agent`** — they are deterministic; they should never depend on a provider/model that can drift.
5. **After editing a scalper's `execute_cycle()` start block, re-run the script once** before the next scheduled tick — unbound-locals only surface at execution time (often gated behind a market-clock/WS check).

## Generalizable rules

1. **`--no_agent=False` + global config change = total failure, not a warning.** Every unpinned LLM-driven trading cron aborts at tick time on any provider/model shift. Trading crons must be `no_agent=True`.
2. **Dispatch wrappers that map a `role` to a sibling script must resolve that path at edit-time.** A single renamed/deleted target → `FileNotFoundError` → truncated "dispatch error" that hides the missing file.
3. **A cron `Ran now: failed` after you fixed the script means the failure is upstream of the script** — check the output file for `RuntimeError: config drifted` or `dispatch error`, not just the stderr snippet.
4. **Keep trading-script copies in sync across all homes.** Three copies exist: `profiles/<name>/scripts/`, `hermes/scripts/`, `trading-system-overhaul-2026-07-23/scripts/`. Sync all three on any change; line-count mismatch is an early warning (2026-08-04 copies diverged by 749 lines silently).
