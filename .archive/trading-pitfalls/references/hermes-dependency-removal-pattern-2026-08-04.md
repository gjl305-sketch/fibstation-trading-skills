# Hermes Dependency Removal Pattern (2026-08-04)

## Problem
Trading scripts in `Desktop/trading-system-overhaul-2026-07-23/scripts/` had fallback paths to `AppData\Local\hermes\config.yaml` and `AppData\Local\hermes\profiles\hermes-trading\.env`. This creates a hidden dependency on the Hermes gateway infrastructure — scripts fail silently if hermes config drifts or the gateway is down.

## Scripts Fixed

### ruthless-momentum-scalper.py
**Before** (lines 103-124): `_get_telegram_creds()` tried env vars first, then fell back to reading `AppData\Local\hermes\config.yaml` via PyYAML.

**After**: Env vars only. No config.yaml fallback.
```python
def _get_telegram_creds():
    """Get Telegram bot token and chat ID from env (loaded from repo .env)."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "8219703246")
    if token:
        return token, chat_id
    return "", ""
```

### moomoo-ruthless-scalper.py
**Before** (lines 94-108): `_get_telegram_creds()` tried env vars, then fell back to `AppData\Local\hermes\profiles\hermes-trading\config.yaml`.

**Before** (lines 468-492): Alpaca clock pre-flight read from `AppData\Local\hermes\profiles\hermes-trading\.env` directly.

**After**: Both use env vars only. The `.env` is loaded by `fib_cron.py` before running scripts.

## Pattern for Future Scripts

When making a trading script standalone:

1. **Remove ALL `AppData\Local\hermes\` paths** — grep for `hermes`, `AppData`, `config.yaml`, `profiles/hermes-trading`
2. **Use `os.environ.get()` for all credentials** — the cron runner (`fib_cron.py`) loads the repo `.env` before executing scripts
3. **Default Telegram chat_id to "8219703246"** — user's chat ID, hardcoded as fallback
4. **Verify with `grep -rn "AppData.*hermes" scripts/*.py`** — should return 0 hits for trading scripts

## Trade Log Locations (for standalone operation)

| Data | Hermes Path | Fib Station Path | Notes |
|------|-------------|------------------|-------|
| Ledger | `hermes/trade_log/ledger.sqlite3` (168MB) | `trading-system-overhaul/trade_log/ledger.sqlite3` | Copied, not moved — hermes gateway still writes to its own copy |
| Decision log | `hermes/scripts/logs/decision_log.jsonl` (1.7MB) | `trading-system-overhaul/scripts/logs/decision_log.jsonl` | Merged (6934 lines) |
| Patterns | `hermes/logs/learned_patterns.jsonl` (701) | `trading-system-overhaul/logs/learned_patterns.jsonl` | Copied |
| State files | `hermes/scripts/ruthless_scalper_state.json` | `trading-system-overhaul/scripts/ruthless_scalper_state.json` | Per-script, already in scripts/ |

**Rule**: When the fib-station directory needs standalone operation, COPY (not move) trade logs from hermes. The hermes gateway still writes to its own copies — don't break it.
