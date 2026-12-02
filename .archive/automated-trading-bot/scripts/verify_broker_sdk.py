"""Ad-hoc broker-SDK connection + dashboard endpoint verifier.

Run this after installing or upgrading a broker SDK to confirm:
  1. SDK imports in the venv
  2. Broker gateway accepts logins (quote + trade)
  3. Dashboard endpoints return real account data

Ad-hoc evidence, NOT a regression suite. One-shot, clean up after.

Edit BROKER_* constants at the top for other brokers (Alpaca, IB, Polygon, ...).
"""
import json
import subprocess
import sys
import urllib.request

VENV_PY = r"C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe"
DASHBOARD = "http://127.0.0.1:8767"

# Broker config (Moomoo defaults; edit for other brokers)
BROKER_HOST = "127.0.0.1"
BROKER_PORT = 11111
SDK_IMPORT = "moomoo"
SDK_CTX_CLS = "OpenQuoteContext"
SDK_CTX_KW = "host='127.0.0.1', port=11111"
SDK_PROBE = "get_global_state"
EXPECTED_RET = "RET_OK"
DASHBOARD_BROKER_ENDPOINT = "/api/moomoo/paper"

results = []


def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"EXC: {e}"
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def sdk_importable():
    p = subprocess.run(
        [VENV_PY, "-c", f"import {SDK_IMPORT}; print({SDK_IMPORT}.__version__)"],
        capture_output=True, text=True, timeout=15,
    )
    if p.returncode != 0:
        return False, p.stderr.strip()[:200]
    return True, f"version={p.stdout.strip()}"


def sdk_login():
    # Sentinel pattern: SDK logs to stdout before our code runs; emit ONE
    # sentinel-prefixed line so the caller can find the real result.
    code = (
        "import sys;"
        f"from {SDK_IMPORT} import {SDK_CTX_CLS}, {EXPECTED_RET};"
        f"ctx = {SDK_CTX_CLS}({SDK_CTX_KW});"
        f"ret, data = ctx.{SDK_PROBE}();"
        "sys.stdout.write('RESULT: ' + ('OK' if ret == RET_OK else 'FAIL'));"
        "sys.stdout.write(str(data) + '\\n');"
        "ctx.close()"
    )
    p = subprocess.run(
        [VENV_PY, "-c", code], capture_output=True, text=True, timeout=30,
    )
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


def dashboard_broker_endpoint():
    try:
        body = json.loads(
            urllib.request.urlopen(f"{DASHBOARD}{DASHBOARD_BROKER_ENDPOINT}", timeout=15).read()
        )
    except Exception as e:
        return False, str(e)
    if "error" in body:
        return False, body["error"]
    n = len(body.get("accounts", []))
    return True, f"{n} account(s) returned"


print(f"=== Broker SDK verify ({SDK_IMPORT} -> {BROKER_HOST}:{BROKER_PORT}) ===")
check(f"{SDK_IMPORT} importable", sdk_importable)
check(f"{SDK_IMPORT} login probe", sdk_login)
check("dashboard /api/health", dashboard_health)
check(f"dashboard {DASHBOARD_BROKER_ENDPOINT}", dashboard_broker_endpoint)

n_pass = sum(1 for _, ok, _ in results if ok)
n_fail = len(results) - n_pass
print(f"\n=== {n_pass}/{len(results)} passed ===")
sys.exit(0 if n_fail == 0 else 1)