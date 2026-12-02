# Session 2026-06-09: crypto-trading-bot-scanner.py Fixes

## Context
Ran the cron job `crypto-trading-bot-scanner` (5-min schedule via `crypto-trading-bot-scanner.py`) and found two issues:

1. **Credential loading broken** - `load_creds()` was parsing YAML incorrectly, returning `ALPACA_API_KEY:PK7...` (with prefix) and trailing newlines
2. **Over-aggressive [SILENT] suppression** - Output was suppressed when candidates existed but none were "ready to trade" (MACD not confirmed)

## Fix 1: Credential Loading (config.yaml vs env vars)

### Problem
The original `load_creds()` in `crypto-trading-bot-scanner.py`:
```python
# BROKEN - included "ALPACA_API_KEY:" prefix and newlines
try: key = line.split('PK7')[0].split()[-1] + 'PK7' + line.split('PK7')[1].split('"')[0].strip(" '\")
```

This produced: `'ALPACA_API_KEY:REPLACE_WITH_ALPACA_API_KEY\n'` — invalid header value for Alpaca API.

### Solution
Updated `load_creds()` to:
1. Check environment variables first (`os.getenv("ALPACA_API_KEY")`, `os.getenv("ALPACA_SECRET_KEY")`) — for cron jobs where session snapshots inject creds
2. Fall back to config.yaml with proper YAML parsing (`line.split("ALPACA_API_KEY:")[-1].strip().strip("'\" ")`)

```python
def load_creds():
    import os
    # First check environment variables (for cron jobs)
    key = os.getenv("ALPACA_API_KEY")
    secret = os.getenv("ALPACA_SECRET_KEY")
    if key and secret:
        return key.strip(), secret.strip()
    
    # Fall back to config.yaml
    key = secret = None
    with open(CONFIG_PATH) as f:
        for line in f:
            if "ALPACA_API_KEY:" in line and "PK7" in line:
                try:
                    # Parse YAML-style: "      ALPACA_API_KEY: REPLACE_WITH_ALPACA_API_KEY"
                    key = line.split("ALPACA_API_KEY:")[-1].strip().strip("'\" ")
                except:
                    pass
            if "ALPACA_SECRET_KEY:" in line:
                try:
                    secret = line.split("ALPACA_SECRET_KEY:")[-1].strip().strip("'\" ")
                except:
                    pass
    return key, secret
```

**Applies to all `no_agent=True` cron scripts**: `fast-crypto-scanner.py`, `crypto-stop-monitor.py`, `sell-off-detector.py`, `live-data-feed.py`, etc.

## Fix 2: Output Logic - Don't Silence Waiting Candidates

### Problem
Original logic returned `[SILENT]` when:
- No candidates AND no orders placed (correct)
- **No ready AND no orders placed AND no skipped** (incorrect — suppressed valid scan output showing candidates waiting for MACD)

This meant running the scanner produced `[SILENT]` whenever MACD wasn't confirmed, hiding market context.

### Solution
Changed to only return `[SILENT]` when literally **no candidates exist at all**:
```python
# Only silent if literally no candidates found at all
if not candidates and not orders_placed:
    return "[SILENT]"
```

Now output always shows:
- Timestamp and candidate count
- "WAITING (MACD not confirmed)" section with candidate details
- Any skipped symbols with reasons

## Verification
After fixes:
- Credential loading returns clean keys: `'REPLACE_WITH_ALPACA_API_KEY'`, `'5a1LTHuScpUzGPXaSiyrP8G26t2eQUPYMNN19NWWEsh9'`
- Alpaca account fetch succeeds (equity: $107,766, 9 positions, 16 open orders)
- Scanner finds 9 candidates (ADA bullish MACD but histogram falling, rest bearish)
- Output displays full context instead of `[SILENT]`

## Files Modified
- `C:\Users\germi\AppData\Local\hermes\scripts\crypto-trading-bot-scanner.py` — both fixes applied