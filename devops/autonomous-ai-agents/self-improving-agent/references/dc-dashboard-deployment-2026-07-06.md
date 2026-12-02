# DC Dashboard Deployment — 2026-07-06

## Context
Replaced the Docker-based dashboard-v3 (which was down because Docker Desktop was not running) with a Python HTTP server serving a Design Component (`.dc.html`) frontend + live Alpaca data API endpoints.

## Architecture

```
browser → http://127.0.0.1:8767/
  ├── / → dashboard-v2.html (DC with 5 agent cards)
  ├── /support.js          → DC React runtime
  ├── /image-slot.js       → Custom element for images
  └── /api/hermes/*
       ├── health          → Server + Alpaca status
       ├── account         → Alpaca equity/cash/BP
       ├── positions       → 11 positions with P&L
       ├── stats           → Trade outcomes summary
       ├── trades          → Recent trade history
       ├── agents          → 5 agent cards with live data
       └── market-clock    → Alpaca clock
```

## Files Deployed

| File | Location | Purpose |
|------|----------|---------|
| `fibo_dashboard_server.py` | `scripts/` | Combined static + API server |
| `dashboard-v2.html` | `scripts/` | Fibo Trading DC (5 agents) |
| `support.js` | `scripts/` | DC React runtime (from fib-station-main) |
| `image-slot.js` | `scripts/` | Image-slot custom element |
| `start_fibo_dashboard.bat` | `scripts/` | Task Scheduler wrapper |
| `register_fibo_dashboard_task.ps1` | `scripts/` | PS1 to register scheduled task |
| `tests/test_fibo_dashboard_server.py` | `scripts/tests/` | TDD test suite |

## Key Code Patterns

### Alpaca Credential Resolution
Read from `config.yaml` with fallback to env vars:
```python
def _alpaca_headers():
    cfg = HERMES_ROOT / "config.yaml"
    for line in cfg.read_text().splitlines():
        if "ALPACA_API_KEY:" in line:
            APCA_KEY = line.split(":", 1)[-1].strip().strip("' \"")
        if "ALPACA_SECRET_KEY:" in line:
            APCA_SECRET = line.split(":", 1)[-1].strip().strip("' \"")
    if not APCA_KEY or not APCA_SECRET:
        APCA_KEY = os.environ.get("ALPACA_API_KEY", "")
        APCA_SECRET = os.environ.get("ALPACA_SECRET_KEY", "")
    return {"APCA-API-KEY-ID": APCA_KEY, "APCA-API-SECRET-KEY": APCA_SECRET}
```

### Generic Alpaca REST GET
Always use `urllib.request`, never the SDK, for dashboard API calls:
```python
def _alpaca_get(path, params=None):
    headers = _alpaca_headers()
    if not headers:
        return {"error": "Alpaca credentials not found"}
    qs = "&".join(f"{k}={v}" for k, v in params.items()) if params else ""
    url = f"{ALPACA_BASE}{path}?{qs}" if qs else f"{ALPACA_BASE}{path}"
    req = urllib.request.Request(url)
    req.add_header("APCA-API-KEY-ID", headers["APCA-API-KEY-ID"])
    req.add_header("APCA-API-SECRET-KEY", headers["APCA-API-SECRET-KEY"])
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())
```

### Agent Card — 5 Agents Mapped
```python
agents = [
    {"id": "ross",    "name": "Ross Scalper",    "asset": "EQUITY", "strategy": "Aggressive",   "status": "Active"},
    {"id": "crypto",  "name": "Crypto-Scalper",  "asset": "CRYPTO", "strategy": "Moderate",     "status": "Active"},
    {"id": "mooeq",   "name": "Moomoo-Equity",    "asset": "EQUITY", "strategy": "Conservative", "status": "Idle"},
    {"id": "moocr",   "name": "Moomoo-Crypto",   "asset": "CRYPTO", "strategy": "Conservative", "status": "Idle"},
    {"id": "hermes",  "name": "Hermes-Orch",     "asset": "ALL",    "strategy": "Hyper-Fibo",   "status": "Active"},
]
```

## Status on Deployment
- Alpaca MCP: active, $111,474 equity, $23,509 BP
- Moomoo OpenD: DOWN (port 11111)
- Docker daemon: NOT running
- All other background services still down: Bridge (8081), Fib Station (3001), Pieces OS (39300), Insider Pulse (8769)
