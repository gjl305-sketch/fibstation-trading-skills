# Fib Station Time API Unavailable in Cron Runs

**Discovered**: 2026-08-02 (two consecutive cron runs at 05:36 UTC and 06:44 UTC, plus 08:43 UTC)

## Symptom
Cron jobs that require timestamps (per `[CRON_TS_REQUIRED]` instruction) attempt to fetch time from `http://127.0.0.1:5000/api/time` — connection refused (exit code 7).

## Root Cause
Fib Station server (port 5000) was not running. The Fib Station provides `/api/time` endpoint for UTC+CT timestamps required by cron job outputs.

## Workaround Used
System clock fallback:
```bash
date -u && date  # UTC then local (CT)
```

## Prevention
1. Ensure Fib Station is running before cron jobs that require timestamps
2. Add health check or dependency in cron wrapper script:
```python
import urllib.request, json, time

def get_timestamp():
    # Try Fib Station first
    try:
        with urllib.request.urlopen("http://127.0.0.1:5000/api/time", timeout=2) as resp:
            data = json.loads(resp.read())
            return data.get("utc"), data.get("ct")
    except Exception:
        pass
    # Fallback to system clock
    import subprocess
    utc = subprocess.check_output(["date", "-u"], text=True).strip()
    ct = subprocess.check_output(["date"], text=True).strip()
    return utc, ct
```

## Recurring Pattern
This occurred in multiple consecutive cron runs (05:36, 06:44, 08:43 UTC) — Fib Station is not auto-started and must be manually launched. Consider adding a startup check or dependency in the cron wrapper.

## Impact on Pattern Learner Cron
The pattern learner cron job output requires timestamps. When Fib Station is down, the fallback works but adds ~200ms overhead. Not critical but indicates infrastructure gap.

## Files
- Fib Station server: `scripts/fib_station.py` (or similar)
- Expected endpoint: `http://127.0.0.1:5000/api/time`
- Cron jobs affected: pattern_learner, any with `[CRON_TS_REQUIRED]`