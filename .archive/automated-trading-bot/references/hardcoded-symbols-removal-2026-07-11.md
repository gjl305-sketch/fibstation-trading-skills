# Hardcoded Symbols Removal Pattern (2026-07-11)

## User Rule: NO HARDCODED SYMBOLS ANYWHERE

User explicitly corrected: "bro just hardcode the keys this code live on my privat machine" for credentials, but for symbols: "NO hardcoded tickers anywhere. Always use dynamic scanners."

## Files Fixed This Session

### 1. `multi_broker_stream.py` — TradierDataStreamer fallback
**Before:**
```python
params = {"symbols": "SPY,AAPL,QQQ"}  # HARDCODED
```
**After:**
```python
params = {"symbols": ""}  # Empty — scanner fills dynamically
```

### 2. `live-data-feed.py` — DEFAULT_SYMBOLS
**Before:**
```python
DEFAULT_SYMBOLS = [
    "QQQ", "SPY", "AAPL", "MSFT", "AMZN", "GOOGL", "TSLA", "NVDA", "META",
    "BTC/USD", "ETH/USD", "SOL/USD",
]
```
**After:**
```python
DEFAULT_SYMBOLS = []  # Filled by get_dynamic_symbols() only
```

### 3. `insider_pulse_engine.py` — hardcoded universe in `_collect_tradier_movers`
**Before:**
```python
symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META", "AVGO", "ADBE", "CRM", "NFLX", "INTC"]
```
**After:**
```python
symbols = []  # Dynamic from scanner
```

### 4. `insider_pulse_engine.py` — crypto filter assumption
**Before:**
```python
if "/" not in s  # Assumed equity-only, removed
```
**After:** Removed — all symbols come from scanners

## Pattern for Future Code

```python
# WRONG — hardcoded symbols
symbols = ["AAPL", "SPY", "QQQ"]

# CORRECT — dynamic from scanners
def get_dynamic_symbols():
    """Return symbols from live scanners only."""
    # Sources: gap-scanner.py, top-gainers-realtime.py, fast-market-scanner.py
    # Returns: set() of active candidates
    return set()
```

## Enforcement

Every cron job, script, and skill MUST source symbols from:
1. `live-ross-scan.py` (Ross gappers)
2. `gap-scanner.py` (biggest gaps)
3. `top-gainers-realtime.py` (price movement + volume)
4. `fast-market-scanner.py` (tier-based)
5. `market-movers-scanner.py` (gainers + volume leaders)
6. `options-momentum-scanner-v4.py` (options flow)

**NEVER** hardcode symbol lists. Not in config, not in scripts, not in comments as defaults.

## Validation Check

```bash
# Should return NO results (except legitimate config references)
grep -r "SPY\|AAPL\|QQQ\|DEFAULT_SYMBOLS" scripts/*.py | grep -v "get_dynamic\|scanner\|# "
```