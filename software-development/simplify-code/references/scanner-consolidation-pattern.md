# Scanner Script Consolidation Pattern

## Problem
Multiple scanner scripts (fast-peak-scanner, fast-market-scanner, stock-gapper-trader, etc.)
each contain duplicate HTTP fetch logic, Telegram delivery, formatting, and error handling.
This creates 100+ lines of copy-paste per script.

## Solution: Shared Utility Module

Create `scanner_utils.py` in the scripts directory with:

```python
# Core utilities to extract:
fetch_tradingview_screener(payload, retries=2, logger=None)  # POST to TV screener API
fetch_json(url, payload=None, headers=None, retries=2, timeout=15, logger=None)  # Generic JSON fetcher
send_telegram(message, bot_token=None, chat_id=None)  # Telegram bot delivery
setup_logging(name, level=logging.INFO)  # Consistent logging
format_pct(value)  # "+5.2%" formatting
format_price(value)  # "$12.34" formatting
format_scan_results(results, title, max_items=10)  # Telegram-friendly output
is_market_hours(dt=None)  # 9:30-16:00 ET check
is_extended_hours(dt=None)  # 4:00-20:00 ET check
now_et()  # Current Eastern Time
load_config(config_path=None)  # YAML/JSON config loader
```

## Refactoring Pattern

In each scanner script, replace inline imports + fetch functions with:

```python
try:
    from scanner_utils import fetch_tradingview_screener, setup_logging, format_pct
    _LOG = setup_logging("script-name")
except ImportError:
    _LOG = None
    # Fallback inline definition (for scripts that run before scanner_utils exists)
```

Then replace every `json.dumps(payload).encode()` + `urllib.request` block with a single call:

```python
result = fetch_tradingview_screener(payload, retries=2, logger=_LOG)
```

## Consolidation Targets

When two functions differ only in a string literal or parameter:
- Extract the common logic into a helper with the varying part as a parameter
- Call the helper from both original locations
- Example: `av_enrich()` and `av_history()` → `_av_run(subcmd, *args)`

## Cron-to-Skill Mapping

When auditing cron jobs, create a `LOG.md` in the scripts directory mapping:
- Cron job name → script file → skill(s) → schedule → status
- Flag disabled jobs with delivery errors
- Identify duplicate/overlapping scanners
- Note one-shot scripts not referenced by any cron (archive candidates)

## Verification

After refactoring, always verify:

```bash
python script-name.py --help  # or --dry-run flag
python -c "import scanner_utils; print('OK')"
```
