# Scanner Cache Source String Accumulation Bug

## Problem
The scanner endpoint (`/api/hermes/scanner`) returned a `source` field that accumulated recursive `scanner:cache:` prefixes, eventually becoming strings like:
```
cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:scanner:cache:moomoo:pre
```

## Root Cause (in `hermes-bridge.py`)

Two locations in the `_do_scan()` function:

1. **Line 535-536** (reading cached scanner results):
   ```python
   src = scan.get("source", "")
   # When get_scanner_results() reads the cache file, it prepends "cache:"
   # So cache file has "moomoo:pre" → get_scanner_results returns "cache:moomoo:pre"
   # Then _do_scan does: src = f"scanner:{src}" → "scanner:cache:moomoo:pre"
   # But if the cache file was ALREADY corrupted with "cache:scanner:cache:moomoo:pre"...
   ```

2. **Line 560** (seeding from last_premarket_rank.json):
   ```python
   _upsert(cached.get("top_gainers") or [], f"cache:{cached.get('source', 'unknown')}")
   # If cached source is already "scanner:cache:moomoo:pre", this creates
   # "cache:scanner:cache:moomoo:pre" which then gets read back and the cycle continues
   ```

## Fix Applied

**Location 1 (line 535 area):**
```python
src = scan.get("source", "")
# Avoid double-prefixing: if source already starts with "scanner:" or "cache:", don't add another
if not src.startswith("scanner:") and not src.startswith("cache:"):
    src = f"scanner:{src}"
_upsert(_normalize_gainer_rows(scan_rows), src)
sources_used.append(src)
```

**Location 2 (line 560 area):**
```python
cached_src = cached.get('source', 'unknown')
if not cached_src.startswith('cache:'):
    cached_src = f"cache:{cached_src}"
_upsert(cached.get("top_gainers") or [], cached_src)
```

## Files Modified
- `C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/hermes-bridge.py`

## Cache Files Cleaned
- `C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/logs/last_premarket_rank.json` (project root)
- `C:/Users/germi/AppData/Local/hermes/scripts/logs/last_premarket_rank.json` (Hermes root)

Both files had corrupted `source` fields and `sources_used` arrays with recursive prefixes. Fixed by rewriting with clean `source: "moomoo:pre"`.

## Verification
```bash
# Before fix: source = "cache:scanner:cache:scanner:cache:scanner:cache:..."
# After fix:  source = "cache:moomoo:pre" (clean, single prefix)
curl http://127.0.0.1:5000/api/hermes/scanner | jq '.scan.source'
```

## Lesson
When building source tracking strings that get written to cache and later read back to generate new source strings, **always check for existing prefixes before adding new ones**. A cache-write → cache-read → cache-write cycle without prefix checks will cause exponential string growth that corrupts the data and breaks downstream consumers (API responses, UI displays, etc.).