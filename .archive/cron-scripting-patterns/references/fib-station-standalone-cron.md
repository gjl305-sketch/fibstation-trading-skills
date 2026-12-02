# Fib Station Standalone Cron Pattern (2026-08-04)

## Context
User reorganized the trading system: all trading scripts moved from `trading-system-overhaul-2026-07-23` to `fib-station-main/scripts/`, created a standalone cron system in `fib-station-main/scripts/cron/` that runs independently of Hermes gateway.

## Key Design

### Cron Runner (`fib_cron.py`)
- Pure Python, no Hermes dependency
- Loads repo-local `.env` from fib-station-main root
- Runs scripts with `cwd=ROOT` (repo root) so relative paths work
- Task-Scheduler targetable: `python scripts\cron\fib_cron.py run-once` or `poll`
- Logs to `scripts/cron/runner.log`
- Time-gating in ET (market hours 5-19 ET, weekdays only)

### Jobs Config (`jobs.json`)
```json
{
  "description": "Standalone Fib Station cron — no Hermes gateway dependency...",
  "jobs": [
    {"id": "ruthless-momentum-scalper", "run_every_minutes": 2, "only_hours_et": [5..19], "script": "ruthless-momentum-scalper.py"},
    {"id": "moomoo-ruthless-scalper", "run_every_minutes": 2, "only_hours_et": [5..19], "script": "moomoo-ruthless-scalper.py"},
    {"id": "alpaca-position-alert-cycle", "run_every_minutes": 1, "only_hours_et": [4..19], "script": "position-alert-cycle.py"},
    {"id": "pattern-learner", "run_every_minutes": 15, "only_hours_et": [4..19], "script": "pattern_learner.py"},
    {"id": "eod-flatten", "run_every_minutes": 5, "only_hours_et": [15,16,17,18], "script": "eod-flatten-extended.py"}
  ]
}
```

### Trading Scripts Self-Contained
All trading scripts now load credentials from repo `.env` (searched from CWD + script dir + parent dirs) — no Hermes config.yaml fallback, no profile dependency.

**Pattern in ruthless-momentum-scalper.py:**
```python
def load_alpaca_creds():
    # 1. Explicit env vars (set by cron runner)
    key = os.environ.get("ALPACA_API_KEY", "")
    secret = os.environ.get("ALPACA_SECRET_KEY", "")
    if key and secret:
        return key, secret
    # 2. Repo-local .env (searched from CWD, script dir, parent dirs)
    for env_dir in (os.getcwd(), os.path.dirname(os.path.abspath(__file__)),
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))):
        env_path = os.path.join(env_dir, ".env")
        if os.path.exists(env_path):
            # load_dotenv or minimal parser
            ...
    # 3. NO Hermes config.yaml fallback — fully decoupled
    return os.environ.get("ALPACA_API_KEY", ""), os.environ.get("ALPACA_SECRET_KEY", "")
```

**Pattern in moomoo-ruthless-scalper.py:**
```python
def _get_telegram_creds():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "8219703246")
    if token:
        return token, chat_id
    return "", ""  # No Hermes config.yaml lookup
```

### Position Alert Cycle (self-contained)
```python
# Loads .env from repo root, no Hermes dependency
_ENV_DIR = os.path.dirname(os.path.abspath(__file__))
for _candidate in (_ENV_DIR, os.path.dirname(_ENV_DIR), os.getcwd()):
    _env_path = os.path.join(_candidate, ".env")
    if os.path.exists(_env_path):
        # load .env
        break
```

### Pattern Learner (already repo-relative)
Uses `Path(__file__).resolve().parent.parent` for repo root, reads logs from repo-relative paths.

## Verification
Ran `python scripts/cron/fib_cron.py run-once` — all 5 jobs executed successfully:
- ruthless-momentum-scalper: OK
- moomoo-ruthless-scalper: OK (fixed missing ALPACA_BASE + alpaca_headers)
- alpaca-position-alert-cycle: OK (silent, no positions)
- pattern-learner: OK (7 new decisions, 0 new events)
- eod-flatten: OK (cancelled 1 order, closed ADGM)

## Registration
PowerShell script `register-fib-cron.ps1` creates Task Scheduler task running `python scripts\cron\fib_cron.py poll` on logon.

## Key Lesson
**When moving scripts to a new standalone repo:**
1. Copy `.env` to new repo root
2. Remove all Hermes config.yaml / profile dependencies
3. Make scripts search for `.env` from CWD + script dir + parents
4. Create cron runner that loads `.env` before running jobs
5. Set `cwd=repo_root` when spawning subprocesses
6. Verify with `run-once` before scheduling