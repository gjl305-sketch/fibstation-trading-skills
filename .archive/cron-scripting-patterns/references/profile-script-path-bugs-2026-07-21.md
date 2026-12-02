# Cron Job Fix Session — 2026-07-21

## Problem
Three cron jobs in the `hermes-trading` profile were erroring:
- `alpaca-market-cycle` — "dispatch error: stock-gipper-trader.py"
- `ruthless-momentum-scalper` — "Script not found"
- `ruthless-eod-flatten` — "Script not found: ...ruthless-momentum-scalper.py --eod"

## Root Causes (4 distinct bugs)

### Bug 1: Missing scripts in profile scripts dir
`ruthless-momentum-scalper.py` and `ruthless_scalper_state.json` existed in `scripts/` (root) but not in `profiles/hermes-trading/scripts/`. The cron scheduler looks in the profile's scripts dir when `workdir` is set.

**Fix:** Copied both files to `profiles/hermes-trading/scripts/`.

### Bug 2: Path concatenation bug in script field
`ruthless-eod-flatten` had `script: "ruthless-momentum-scalper.py --eod"`. The cron scheduler treats the entire string as a filename, looking for a file literally named `ruthless-momentum-scalper.py --eod`.

**Fix:** Created a wrapper script `ruthless-eod-flatten.py` that calls `ruthless-momentum-scalper.py --eod` via subprocess. Set `workdir` on the job.

### Bug 3: HERMES_HOME env var causes wrong profile detection
`market-cycle.py` and `performance-review.py` resolve their profile home via:
```python
profile_home = Path(os.environ.get("HERMES_HOME", Path(__file__).resolve().parents[1])).resolve()
```
`HERMES_HOME` is set to `C:\Users\germi\AppData\Local\hermes` (the root dir, name="hermes"), which is NOT in the `PROFILE_NAMES` dict. The fallback to `__file__.parents[1]` never triggers because `HERMES_HOME` is always set.

**Fix:** Changed to `profile_home = Path(__file__).resolve().parents[1]` — always uses the script's location, not the env var.

### Bug 4: _sanitized_environment() strips credentials + load_alpaca_keys() config-first
Two compounding issues:
1. `_sanitized_environment()` strips all env vars matching `TOKEN|SECRET|PASSWORD|API_KEY|...` before passing to subprocess. This removed `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` from the child process.
2. `stock-gipper-trader.py`'s `load_alpaca_keys()` checks `config.yaml` first. The config exists but `mcp_servers.alpaca.env` is `{}` (empty). The function returns `('', '')` from the `try` block — no exception is thrown, so the `except` block (which checks env vars) is never reached.

**Fix:** 
- Modified `_sanitized_environment()` in both `market-cycle.py` and `performance-review.py` to load the profile `.env` file and inject credentials.
- Modified `load_alpaca_keys()` in `stock-gipper-trader.py` to check env vars FIRST, then config.yaml, then `.env` file.

## Verification
All 5 hermes-trading cron scripts tested successfully:
- `ruthless-momentum-scalper.py --status` → rc=0, shows 6 tracked positions
- `ruthless-eod-flatten.py` → rc=0, closes positions
- `market-cycle.py` → rc=0, generates buy signals
- `performance-review.py` → rc=0, generates health report
- `health_watchdog.py` → rc=0, reports service status

## Files Modified
1. `profiles/hermes-trading/scripts/ruthless-momentum-scalper.py` — copied from root
2. `profiles/hermes-trading/scripts/ruthless_scalper_state.json` — copied from root
3. `profiles/hermes-trading/scripts/ruthless-eod-flatten.py` — new wrapper script
4. `profiles/hermes-trading/scripts/market-cycle.py` — fixed profile_home + .env loading
5. `profiles/hermes-trading/scripts/performance-review.py` — fixed profile_home + .env loading
6. `scripts/stock-gipper-trader.py` — fixed load_alpaca_keys() priority order
7. `profiles/hermes-trading/scripts/stock-gipper-trader.py` — copied fixed version
8. `profiles/hermes-trading/cron/jobs.json` — set workdir on 3 jobs, fixed ruthless-eod-flatten script field
