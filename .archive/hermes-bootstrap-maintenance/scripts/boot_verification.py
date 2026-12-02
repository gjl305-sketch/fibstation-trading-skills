#!/usr/bin/env python3
"""
Bootstrap Verification Script

Automated health check for prefill_boot.md sequence.
Run: python scripts/boot_verification.py
"""

import os
import subprocess
import sys
from pathlib import Path

HERMES_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))

def run(cmd: str, timeout: int = 5) -> tuple[bool, str]:
    """Run command, return (success, output)."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout.strip()
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT"
    except Exception as e:
        return False, str(e)

def check_health() -> dict:
    """Run all boot verification checks."""
    checks = {}
    
    # 1. prefill_boot.md exists
    checks["prefill_boot.md"] = (HERMES_HOME / "prefill_boot.md").exists()
    
    # 2. shared-notes.md exists
    checks["shared-notes.md"] = (HERMES_HOME / "shared-notes.md").exists()
    
    # 3. personal.md exists (for current agent - approximate)
    checks["personal.md (hermes)"] = (HERMES_HOME / "agents" / "hermes" / "personal.md").exists()
    checks["personal.md (hermes-trading)"] = (HERMES_HOME / "agents" / "hermes-trading" / "personal.md").exists()
    
    # 4. Honcho peer card (curl to local API)
    ok, out = run("curl -s http://localhost:8000/api/peer-card/user 2>/dev/null || echo 'FAIL'")
    checks["Honcho peer card"] = ok and "FAIL" not in out
    
    # 5. Headroom proxy
    ok, out = run("curl -s http://localhost:8787/health 2>/dev/null || echo 'FAIL'")
    checks["Headroom proxy"] = ok and '"status":"healthy"' in out and '"ready":true' in out
    
    # 6. Headroom exclusions
    ok, out = run("docker inspect headroom-proxy --format '{{json .Config.Env}}' 2>/dev/null | grep -i exclude_tools || echo 'FAIL'")
    checks["Headroom exclusions"] = ok and "read_file" in out and "headroom_retrieve" in out
    
    # 7. Alpaca MCP (check config)
    ok, out = run("grep -A5 'alpaca:' ~/.hermes/config.yaml 2>/dev/null | grep enabled || echo 'FAIL'")
    checks["Alpaca MCP configured"] = ok and "enabled: true" in out
    
    # 8. Moomoo OpenD (port 11111)
    ok, out = run("timeout 2 bash -c '</dev/tcp/localhost/11111' 2>/dev/null && echo OK || echo FAIL")
    checks["Moomoo OpenD"] = ok and "OK" in out
    
    # 9. Chrome DevTools MCP (config)
    ok, out = run("grep -A10 'Chrome DevTools' ~/.hermes/config.yaml 2>/dev/null || echo 'FAIL'")
    checks["Chrome DevTools MCP configured"] = ok and "chrome-devtools" in out
    
    # 10. Pieces OS (port 39300)
    ok, out = run("timeout 2 bash -c '</dev/tcp/localhost/39300' 2>/dev/null && echo OK || echo FAIL")
    checks["Pieces OS"] = ok and "OK" in out
    
    # 11. Gateway (Task Scheduler)
    ok, out = run("schtasks /query /tn Hermes_Gateway 2>/dev/null | grep -i running || echo 'FAIL'")
    checks["Gateway Task Scheduler"] = ok and "RUNNING" in out.upper()
    
    # 12. Dashboard (8767)
    ok, out = run("curl -s http://localhost:8767/ 2>/dev/null | head -1 || echo 'FAIL'")
    checks["Dashboard"] = ok and ("html" in out.lower() or "dashboard" in out.lower() or len(out) > 100)
    
    # 13. Cron jobs
    ok, out = run("hermes cron list 2>/dev/null | grep -c enabled || echo '0'")
    checks["Cron jobs"] = ok and int(out) > 0
    
    # 14. context-notes.md
    checks["context-notes.md"] = (HERMES_HOME / "context-notes.md").exists()
    
    # 15. Ruflo MCP (health endpoint)
    ok, out = run("curl -s http://localhost:8001/health 2>/dev/null || echo 'FAIL'")
    checks["Ruflo MCP"] = ok and "healthy" in out.lower()
    
    return checks

def main():
    print("=== Bootstrap Verification ===\n")
    checks = check_health()
    
    passed = sum(1 for v in checks.values() if v)
    total = len(checks)
    
    for name, result in checks.items():
        status = "OK" if result else "FAIL"
        print(f"  {status} {name}")
    
    print(f"\n{'='*40}")
    print(f"Passed: {passed}/{total}")
    print(f"{'='*40}")
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())