# Broker SDK Install + Verify

When the broker gateway (OpenD, IB Gateway, Alpaca-equivalent, etc.) is listening
on its documented port but Python endpoints return `"module not found"` /
`"SDK not installed"`, the fix is a **pip install**, not a code rewrite.
This reference captures the install + verify workflow for Moomoo (`moomoo-api`),
the lessons that generalize to any broker SDK, and the sentinel-pattern verify
script that survives noisy library logging.

## Symptoms that point at a missing package (not broken code)

| Signal | What it really means |
|---|---|
| `[ERROR] moomoo-api not installed. Please run /install-moomoo-opend` | The skill's startup probe is doing `pip show moomoo-api` — fix is `pip install moomoo-api` |
| Dashboard `/api/health` reports `moomoo_python: true` | False positive — health check only verifies the venv `python.exe` exists, not whether `moomoo` is importable. Always test with an actual `import moomoo`. |
| Dashboard `/api/moomoo/paper` returns `{"error":"moomoo SDK not installed"}` | Direct-import path (`from moomoo import OpenSecTradeContext`) hit `ImportError`. Same root cause as the skill scripts. |
| OpenD / gateway port IS listening (`netstat -an | grep :11111`) | The gateway daemon is fine. Only the Python client side is broken. |
| `pip list | grep moomoo` returns nothing | Confirms the install was never done. |

**Rule**: When the gateway port is listening but every Python caller reports
"SDK not installed", suspect missing package first. The fix is one
`pip install`, not editing any script.

## Moomoo install recipe (verified 2026-06-28)

The dashboard server (`dashboard-server.py`) runs from the hermes-agent venv.
The cron scripts (`hermes-self-scan.py` etc.) also import moomoo from the same
venv. Install in the venv that the dashboard process actually uses:

```bash
"C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" \
  -m pip install --upgrade "moomoo-api>=10.5.6508"
```

Then restart the dashboard so it re-imports:

```powershell
Get-ScheduledTask -TaskName 'HermesDashboard' | Start-ScheduledTask
```

**Crypto support** requires `moomoo-api >= 10.5.6508` (first version with
`OpenCryptoTradeContext`). Use `>=` not `==`.

## Verify pattern that survives library logging

When running a Python connection probe via `subprocess`, the SDK (moomoo,
alpaca-py, polygon) emits multi-line log entries to stdout **before** your code
runs. Naive `print(result)` parsing misses the real result line. Two robust
patterns:

### Pattern A — sentinel line (preferred)

```python
import sys
from moomoo import OpenQuoteContext, RET_OK
ctx = OpenQuoteContext(host='127.0.0.1', port=11111)
ret, data = ctx.get_global_state()
# Emit ONE line prefixed with a sentinel that won't appear in the SDK's logs.
sys.stdout.write('RESULT: ' + ('OK' if ret == RET_OK else 'FAIL'))
sys.stdout.write(' server_ver=' + str(data.get('server_ver')))
sys.stdout.write(' qot=' + str(data.get('qot_logined')))
sys.stdout.write(' trd=' + str(data.get('trd_logined')) + '\n')
sys.stdout.flush()
ctx.close()
```

In the verifier, parse the line that starts with `RESULT:`:

```python
line = next((l for l in p.stdout.splitlines() if l.startswith("RESULT:")), None)
```

### Pattern B — write to a known file (when stdout is hopeless)

```python
import json
result = {"ret": RET_OK == ret, "data": data}
with open(r"C:\Users\germi\AppData\Local\Temp\sdk_probe.json", "w") as f:
    json.dump(result, f)
```

Then read the JSON file from the caller. File-based handoff is bulletproof but
leaves a file behind — clean up in the verifier.

### Why multi-line `;`-chained `python -c` fails

```python
subprocess.run([py, "-c",
    "from moomoo import OpenQuoteContext\n"      # \n becomes ONE line
    "ctx = OpenQuoteContext(host='127.0.0.1', port=11111)\n"  # when joined with
    "ret, data = ctx.get_global_state()\n"      # shell escaping
    "print('OK' if ret == RET_OK else 'FAIL', data)"])
```

Embedding `\n` in a `python -c` string usually produces `SyntaxError: invalid
syntax` because shell escaping mangles newlines. Two reliable alternatives:

1. **Heredoc / `write_file` to a real file** then `subprocess.run([py, file])`.
2. **One-line `; `-joined statement** with sentinel output (no newlines):

   ```python
   subprocess.run([py, "-c",
       "import sys;"
       "from moomoo import OpenQuoteContext, RET_OK;"
       "ctx = OpenQuoteContext(host='127.0.0.1', port=11111);"
       "ret, data = ctx.get_global_state();"
       "sys.stdout.write('OK' if ret == RET_OK else 'FAIL' + str(data) + '\\n');"
       "ctx.close()"])
   ```

## Reusable verifier script

Drop this in `C:\Users\germi\AppData\Local\Temp\hermes-verify-broker-sdk.py`,
edit `BROKER_*` constants at the top, run it. Saved under
`scripts/verify_broker_sdk.py` in this skill.

```python
"""Ad-hoc broker-SDK connection + dashboard endpoint verifier.

Run this after installing or upgrading a broker SDK to confirm:
  1. SDK imports in the venv
  2. Broker gateway accepts logins (quote + trade)
  3. Dashboard endpoints return real account data

Ad-hoc evidence, NOT a regression suite. One-shot, clean up after.
"""
import json, os, subprocess, sys, urllib.request

VENV_PY = r"C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe"
DASHBOARD = "http://127.0.0.1:8767"
BROKER_HOST = "127.0.0.1"
BROKER_PORT = 11111          # Moomoo OpenD
SDK_IMPORT = "moomoo"        # Package name to import
SDK_CONNECT_CTX = (           # Connection-construction call (one-liner)
    "OpenQuoteContext(host='127.0.0.1', port=11111)"
)
SDK_PROBE = "get_global_state"  # Method on the context that returns (ret, data)
EXPECTED_RET_NAME = "RET_OK"    # Sentinel value meaning "success"

results = []
def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"EXC: {e}"
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")

def sdk_importable():
    p = subprocess.run([VENV_PY, "-c", f"import {SDK_IMPORT}; print({SDK_IMPORT}.__version__)"],
                       capture_output=True, text=True, timeout=15)
    if p.returncode != 0:
        return False, p.stderr.strip()[:200]
    return True, f"version={p.stdout.strip()}"

def sdk_login():
    code = (
        "import sys;"
        f"from {SDK_IMPORT} import {SDK_CONNECT_CTX.split('(')[0]}, {EXPECTED_RET_NAME};"
        f"ctx = {SDK_CONNECT_CTX};"
        f"ret, data = ctx.{SDK_PROBE}();"
        "sys.stdout.write('RESULT: ' + ('OK' if ret == RET_OK else 'FAIL'));"
        "sys.stdout.write(str(data) + '\\n');"
        "ctx.close()"
    )
    p = subprocess.run([VENV_PY, "-c", code], capture_output=True, text=True, timeout=30)
    line = next((l for l in p.stdout.splitlines() if l.startswith("RESULT:")), None)
    if not line or "RESULT: OK" not in line:
        return False, line or p.stdout[:200]
    return True, line[len("RESULT: "):][:120]

def dashboard_health():
    try:
        body = json.loads(urllib.request.urlopen(f"{DASHBOARD}/api/health", timeout=5).read())
    except Exception as e:
        return False, str(e)
    return (True, str(body)) if body.get("alpaca") else (False, str(body))

def dashboard_broker_endpoint(path):
    try:
        body = json.loads(urllib.request.urlopen(f"{DASHBOARD}{path}", timeout=15).read())
    except Exception as e:
        return False, str(e)
    if "error" in body:
        return False, body["error"]
    n = len(body.get("accounts", []))
    return True, f"{n} account(s) returned"

print("=== Broker SDK verify ===")
check(f"{SDK_IMPORT} importable", sdk_importable)
check(f"{SDK_IMPORT} login probe", sdk_login)
check("dashboard /api/health", dashboard_health)
check(f"dashboard {BROKER_HOST}:{BROKER_PORT} endpoint", lambda: dashboard_broker_endpoint("/api/moomoo/paper"))

n_pass = sum(1 for _, ok, _ in results if ok)
n_fail = len(results) - n_pass
print(f"\n=== {n_pass}/{len(results)} passed ===")
sys.exit(0 if n_fail == 0 else 1)
```

## Same shape, other brokers

The pattern generalizes — install the broker's Python client into the venv that
the dashboard / cron scripts use, restart the dashboard, verify with the
sentinel pattern. No broker-specific code review needed.

| Broker | Package | Gateway port | Health endpoint |
|---|---|---|---|
| Moomoo | `moomoo-api >= 10.5.6508` | 11111 (OpenD) | `get_global_state()` returns `server_ver`, `qot_logined`, `trd_logined` |
| Alpaca | `alpaca-py` | (REST API, no local daemon) | `GET https://paper-api.alpaca.markets/v2/account` |
| Tradier | (no SDK, use `requests`) | (REST API) | `GET /v1/markets/quotes` |
| IB | `ib_insync` | 7497 (TWS) / 4001 (IB Gateway) | `ib.connect()` then `ib.isConnected()` |
| Polygon | `polygon-api-client` | (REST API) | `client.get_market_status("US")` |

## Reference: dashboard endpoint health check

Quickly confirm the dashboard is serving live broker data, not stale:

```bash
curl -s http://127.0.0.1:8767/api/health | python -m json.tool
curl -s http://127.0.0.1:8767/api/moomoo/paper | python -m json.tool
curl -s http://127.0.0.1:8767/api/alpaca/portfolio | python -m json.tool
```

`accounts: []` or `error: "..."` → SDK still not wired. Numeric balances →
working.

---

## NEW: Universal Broker SDK Verification Pattern (2026-07-13)

### The Pattern (Generalized from 2026-06-28 Moomoo Fix)

When a broker / data service gateway is listening on its documented port (netstat confirms) but every Python caller returns "module not found" / "SDK not installed" / `ImportError`:

1. **The gateway daemon is fine** — only the Python client side is missing the SDK package
2. **The fix is `pip install <sdk-package>`, not editing any code**
3. **Always verify with real `import <package>` probe** — don't trust `/api/health` Python SDK flags

### Universal Verify Script

```python
#!/usr/bin/env python3
"""Verify broker SDK imports at runtime. Run before any trading script."""
import sys
import subprocess

REQUIRED_SDKS = {
    "moomoo": "moomoo-api",      # Moomoo OpenD Python SDK
    "alpaca": "alpaca-trade-api", # Alpaca REST/WS
    "tradier": "tradier-api",     # Tradier (if available)
}

def check_sdk(import_name: str, pip_name: str) -> bool:
    try:
        __import__(import_name)
        print(f"✅ {import_name} import OK")
        return True
    except ImportError:
        print(f"❌ {import_name} MISSING — run: pip install {pip_name}")
        return False

if __name__ == "__main__":
    all_ok = all(check_sdk(name, pip) for name, pip in REQUIRED_SDKS.items())
    sys.exit(0 if all_ok else 1)
```

### Usage in Cron/Trading Scripts

```python
# At top of moomoo_trade.py, ross_scalper.py, etc.
if not verify_sdk_import("moomoo")[0]:
    sys.exit("Moomoo SDK not installed. Run: pip install moomoo-api")
```

### Cron Integration

```bash
# In job script before scanning:
python scripts/verify_broker_sdk.py || exit 1
```

### Pitfalls Avoided

1. **Don't edit code** when the error is `ImportError` on a known broker SDK
2. **Don't trust `/api/health`** Python SDK flags without real import verification
3. **Don't assume** the venv has the SDK just because the gateway is running
4. **Install in correct venv** — Hermes uses `C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe`

### Related Files
- `scripts/verify_broker_sdk.py` — Reusable verifier (add to skill)
- `scripts/moomoo_trade.py` — Uses Moomoo SDK, verified working
- `scripts/ross_scalper.py` — Uses Moomoo SDK for L2 confirmation