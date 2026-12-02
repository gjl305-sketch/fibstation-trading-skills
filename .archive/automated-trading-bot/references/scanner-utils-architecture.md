# Scanner Utils Architecture

## Overview

`scanner_utils.py` is a shared utility module under `C:\Users\germi\AppData\Local\hermes\scripts\scanner_utils.py`. It consolidates duplicate HTTP fetch, formatting, and session detection logic that was previously inlined across 6+ scanner scripts.

## What It Provides (11 exports)

| Export | Purpose | Used By |
|--------|---------|---------|
| `fetch_tradingview_screener(payload, retries=2, logger)` | POST to TV scanner API with 429 backoff | All scanners |
| `fetch_json(url, payload, headers, retries, timeout, logger)` | Generic JSON fetcher for non-TV endpoints | All scanners |
| `format_mcap(val)` | Market cap: `$1.2B` / `$345M` / `$50K` | All scanners |
| `format_volume(val)` | Volume: `2.5M` / `500K` / `50` | All scanners |
| `format_price(val)` | Price: `$12.34` or `$0.1234` | premarket-alert |
| `format_pct(val)` | Percent: `+5.20%` or `-3.10%` | gap-scanner + others |
| `fmt_time(dt)` | Time: `9:30 AM ET` | gap-scanner, market-movers |
| `now_et()` / `get_session_info()` | Current ET datetime + session label | All scanners |
| `build_gap_payload(opts)` | Reusable gap % payload for TV | gap-scanner |
| `build_movers_payload(...)` | Reusable gainer payload for TV | top-gainers-realtime |
| `format_row(d)` | Parse TV result row into flat dict | market-movers |
| `setup_logging(name, level)` | Consistent logger setup | Any script |
| `is_market_hours(dt)` | Check if within 9:30-16:00 ET | Any script |
| `parse_common_args(parser, defaults)` | Add standard scanner CLI args | Any script |

## Import Pattern

```python
from scanner_utils import (
    fetch_tradingview_screener, format_mcap, format_volume,
    fmt_time, now_et, get_session_info,
)
```

## Scripts Using scanner_utils

| Script | Lines After | Lines Removed | Functions Replaced |
|--------|-------------|---------------|-------------------|
| gap-scanner.py | 121 | -32 | inline fetch, fmt_mcap, fmt_time, build_payload |
| market-movers-scanner.py | 148 | -21 | inline fetch_tv, fmt_vol, fmt_mcap, fmt_time |
| top-gainers-realtime.py | 111 | -87 | inline fetch_scanner, format_volume, format_mcap, build_payload, get_session_info |
| premarket-alert.py | 233 | -29 | inline fetch_scanner, format_shares, format_price |
| low-float-scanner.py | 269 | -176 | inline fetch_scanner, format_mcap, format_vol, format_shares, get_session_info |
| fast-market-scanner.py | 243 | *already had import* | import now resolves |
| stock-gapper-trader.py | 1063 | *already had import ref* | import now resolves |

**Total: 345 duplicate lines removed, net -157 lines system-wide.**

## Verification

After any changes to scanner_utils.py or dependent scripts:

```bash
# Syntax check all changed files
python -c "
import py_compile
for fn in ['scanner_utils.py', 'gap-scanner.py', ...]:
    with open(fn) as f:
        compile(f.read(), fn, 'exec')
"

# Format correctness
python -c "
from scanner_utils import format_mcap, format_volume, format_price
assert format_mcap(1_500_000_000) == '\$1.5B'
assert format_volume(2_500_000) == '2.5M'
assert format_price(12.34) == '\$12.34'
print('OK')
"
```

## Pitfalls

- Run from the `scripts/` directory so `sys.path` includes the module
- `execute_code` sandbox runs from temp dir — add `sys.path.insert(0, scripts_dir)` before importing
- Signature consistency: `fetch_tradingview_screener` takes a pre-built payload dict, not column/filter parameters. Scripts that need custom payloads build them inline and pass to this function.