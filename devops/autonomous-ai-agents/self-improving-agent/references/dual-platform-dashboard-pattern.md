# Dual-Platform Dashboard Server Pattern

This reference documents the v3 Trading Station Dashboard architecture, used when building or extending a dashboard server that aggregates data from multiple broker platforms (Alpaca + Moomoo) with per-platform toggles and Live/Paper account separation.

## Architecture

```
┌──────────────────────────────────────────────────┐
│                  browser (HTML/JS)                │
│  Platform toggle: Alpaca | Moomoo Paper | Moomoo │
│  Dashboard tab / Trades tab / Backtest tab / ...  │
└────────────┬───────────────────────┬──────────────┘
             │ fetch('/api/...')     │
┌────────────▼───────────────────────▼──────────────┐
│         Python HTTPServer (BaseHTTPRequestHandler)  │
│  /api/portfolios  → composite (Alpaca + Paper +    │
│                       Live + Trades in 1 call)      │
│  /api/alpaca/*    → Alpaca REST API (urllib.request)│
│  /api/moomoo/*    → moomoo SDK (direct import)      │
│  /api/trades      → trade_outcomes.json             │
│  /api/backtest    → trading_backtest.py (subprocess)│
└────────────┬───────────────────────┬──────────────┘
             │                ┌──────┴──────────┐
             │                │  moomoo SDK     │
             │                │  (in-process)   │
             │                │  localhost:11111│
             │                └─────────────────┘
┌────────────▼───────────────────────┐
│   Alpaca REST API (paper-api)      │
└───────────────────────────────────┘
```

## Platform Toggle (Three-Way)

The frontend has three platform buttons that switch the displayed data:

| Button | Data Source | Endpoint |
|--------|------------|----------|
| Alpaca | Paper API ($147K equity example) | `/api/alpaca/portfolio` |
| Moomoo Paper | OpenD SIMULATE accounts | `/api/moomoo/paper` |
| Moomoo Live | OpenD REAL accounts | `/api/moomoo/live` |

JavaScript state management:
```javascript
let activePlatform = 'alpaca';  // or 'moomoo-paper', 'moomoo-live'
let alpacaData = {};
let moomooPaperData = {};
let moomooLiveData = {};
```

The composite `/api/portfolios` endpoint returns all data in one request, then JS selects which to render based on `activePlatform`.

## Moomoo SDK Direct Import (Critical Pattern)

**DO NOT call moomoo CLI scripts via subprocess.** Import the SDK directly into the server process instead.

### What breaks with subprocess:
1. **JSON encoding errors** — `get_all_portfolios.py` crashes at `json.dumps()` with non-serializable types
2. **Debug log lines in stdout** — moomoo SDK writes timestamped log lines (`2026-06-21 12:07:38,...`) to stdout before the JSON payload
3. **Python path resolution** — subprocess needs the exact Windows-path to the venv Python (`C:\Users\...\python.exe`), and falls back to wrong system Python if `os.path.isfile()` check fails
4. **Slow connection overhead** — each subprocess call opens/closes multiple SDK connections (8 SecurityFirm probes)
5. **Timeout chains** — client HTTP timeout + server subprocess timeout = race conditions

### Direct SDK import pattern:

```python
from moomoo import (
    OpenSecTradeContext, TrdMarket, SecurityFirm, TrdEnv, RET_OK
)

host, port = "127.0.0.1", 11111

# Get accounts — try each SecurityFirm
for firm in [SecurityFirm.NONE, SecurityFirm.FUTUINC, ...]:
    ctx = OpenSecTradeContext(host=host, port=port,
        filter_trdmarket=TrdMarket.NONE, security_firm=firm)
    try:
        ret, data = ctx.get_acc_list()
    finally:
        ctx.close()
    if ret == RET_OK and data is not None:
        # Parse account rows
        for i in range(len(data)):
            row = data.iloc[i]
            acc_id = int(getattr(row, 'acc_id', 0))

# Query portfolio per account
ctx = OpenSecTradeContext(host=host, port=port, filter_trdmarket=TrdMarket.NONE)
try:
    # Funds
    ret, acc_data = ctx.accinfo_query(trd_env=trd_env, acc_id=acc_id, refresh_cache=True)
    # Positions
    ret, pos_data = ctx.position_list_query(trd_env=trd_env, acc_id=acc_id, refresh_cache=True)
finally:
    ctx.close()
```

### Live/Paper filter:
```python
def moomoo_direct(trd_env_filter=None):
    """trd_env_filter: 'SIMULATE', 'REAL', or None for all."""
    ...
    trd_env_str = str(safe_get(row, 'trd_env', ''))
    if trd_env_filter and trd_env_str != trd_env_filter:
        continue
    ...
```
This allows separate endpoints for Paper (SIMULATE) and Live (REAL) accounts, each hitting the same OpenD instance but filtering by trading environment.

### Safe data extraction:
The moomoo SDK returns pandas DataFrame rows. Access fields with:
```python
def safe_float(row, key, default=0):
    v = getattr(row, key, None) if hasattr(row, key) else (
        row.get(key) if hasattr(row, 'get') else None)
    try:
        return float(v) if v is not None else default
    except (ValueError, TypeError):
        return default
```

## TDD Test Pattern for API Endpoints

The test suite (`test_dashboard.py`) follows this pattern:

1. **Start server as background process** — subprocess.Popen, wait for health endpoint
2. **Test each endpoint** — urllib.request.urlopen, assert response structure
3. **Graceful degradation** — Alpaca/Moomoo endpoints may return error dicts if not configured; tests handle both cases
4. **Test structure:**
```python
def test(name, fn):
    try:
        fn()
        PASS += 1
    except Exception as e:
        FAIL += 1

test("GET /api/health", lambda: assert_eq(http_get("/api/health")["status"], "ok"))
test("GET /api/alpaca/portfolio", lambda: assert_in("equity", http_get("/api/alpaca/portfolio")))
```

## Verification Checklist

After deploying dashboard changes:
- [ ] Server starts: `python3 -u dashboard-server.py 8765` prints startup banner
- [ ] Health: `GET /api/health` returns `{"status": "ok"}`
- [ ] Alpaca portfolio: `GET /api/alpaca/portfolio` returns equity + positions
- [ ] Moomoo accounts: `GET /api/moomoo/accounts` returns account list
- [ ] Composite: `GET /api/portfolios` returns alpaca + moomoo_paper + moomoo_live
- [ ] Platform toggle switch in browser renders correct data
- [ ] Frontend loads at `http://127.0.0.1:<PORT>/`
- [ ] No zombie ports: `netstat -ano | grep :<PORT> | grep LISTEN` returns exactly 1 process
