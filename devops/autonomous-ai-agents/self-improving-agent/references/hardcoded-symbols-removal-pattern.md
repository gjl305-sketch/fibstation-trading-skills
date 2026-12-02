# Hardcoded Symbols Removal Pattern

## Pitfall
Trading scripts accumulate hardcoded symbol lists over time. These become stale, prevent dynamic scanning, and create false confidence that the bot is "working" when it's only watching a fixed set.

## Detection Pattern
```bash
# Find hardcoded symbol arrays
grep -rn 'DEFAULT_SYMBOLS\|symbols\s*=\s*\[' scripts/
grep -rn '"AAPL"\|"SPY"\|"QQQ"\|"TSLA"' scripts/ | grep -v test
```

## Fixes Applied This Session

### 1. `multi_broker_stream.py` — Tradier Fallback
**Before**:
```python
params = {"symbols": ",".join(symbols) if symbols else "SPY,AAPL,QQQ"}
```

**After**:
```python
if not symbols:
    symbols = get_dynamic_universe() if "get_dynamic_universe" in globals() else []
params = {"symbols": ",".join(symbols) if symbols else ""}
```

### 2. `live-data-feed.py` — Default Symbols
**Before**:
```python
DEFAULT_SYMBOLS = [
    "QQQ", "SPY", "AAPL", "MSFT", "AMZN", "GOOGL", "TSLA", "NVDA", "META",
    "BTC/USD", "ETH/USD", "SOL/USD",
]
```

**After**:
```python
DEFAULT_SYMBOLS = []  # Filled by get_dynamic_symbols()
```

**And** `get_dynamic_symbols()` no longer seeds from `DEFAULT_SYMBOLS`:
```python
def get_dynamic_symbols(limit=30):
    symbols = set()  # Was: set(DEFAULT_SYMBOLS)
    # ... fetch from CoinGecko, scanners
    return list(symbols)[:30]
```

### 3. `insider_pulse_engine.py` — Hardcoded Watchlist
**Before**:
```python
symbols = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "PLTR", "SMCI", "SPY", "QQQ"]
```

**After**:
```python
symbols = get_dynamic_universe() if "get_dynamic_universe" in globals() else []
```

## Rule
**All symbol lists must come from live scanners**, not static arrays. The only acceptable "defaults" are:
- Empty list `[]` (dynamic only)
- Scanner function references `get_dynamic_universe()`, `get_dynamic_symbols()`

## Verification
```bash
# Should return no hardcoded symbols in production scripts
grep -rn '"AAPL"\|"SPY"\|"QQQ"\|"TSLA"\|"NVDA"\|"MSFT"\|"AMZN"\|"GOOGL"\|"META"' \
  scripts/*.py scripts/trading/*.py | grep -v test | grep -v "# " | grep -v "symbol.*=.*symbol"
```