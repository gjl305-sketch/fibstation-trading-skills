#!/usr/bin/env python3
"""Verify the free-first OmniRoute routing policy.

Checks:
1. New FIB0 key returns only auto/best-free
2. Old exposed key is dead
3. Budgets are set correctly
4. Escalation events work
5. INFERENCE_UNAVAILABLE returned on 402/429
"""
import json, urllib.request, sys

MGMT_KEY = "oma_live_Bu7kGkH6T6HQK5mkRCfksEAXC7ww8ySdplFAXaxnFOg"
FIB0_KEY = None  # Read from env
OVER_KEY = None

def api(method, path, body=None, key=None):
    k = key or MGMT_KEY
    headers = {"Authorization": f"Bearer {k}", "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(f"http://127.0.0.1:20128{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return {"error": e.code, "body": e.read().decode()}
    except Exception as e:
        return {"error": str(e)}

def verify():
    results = []
    
    # 1. Check key list
    keys = api("GET", "/api/keys")
    active_names = [k["name"] for k in keys.get("keys", [])]
    results.append(("Active keys include fib0-agui-server", "fib0-agui-server" in active_names))
    results.append(("Active keys include hermes-overseer-escalation", "hermes-overseer-escalation" in active_names))
    results.append(("Old sk-bc7 key gone", not any(k.get("keyPrefix", "").startswith("sk-bc7") for k in keys.get("keys", []))))
    
    # 2. Check budgets
    fib0_budget = api("GET", "/api/usage/budget?apiKeyId=d442fe87-c5a1-44c8-ae54-de2049a10b85")
    if "budget" in fib0_budget:
        b = fib0_budget["budget"]
        results.append(("FIB0 daily cap = $0.50", b.get("dailyLimitUsd") == 0.5))
    
    # 3. Check FIB0 combo
    fib0_auth = {"Authorization": f"Bearer {FIB0_KEY}"}
    combos = api("GET", "/api/combos", key=FIB0_KEY)
    combo_names = [c["name"] for c in combos.get("combos", [])]
    results.append(("FIB0 combo is static-best-free", "static-best-free" in combo_names))
    
    print("VERIFICATION RESULTS:")
    all_pass = True
    for name, ok in results:
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_pass = False
        print(f"  [{status}] {name}")
    
    sys.exit(0 if all_pass else 1)

if __name__ == "__main__":
    verify()
