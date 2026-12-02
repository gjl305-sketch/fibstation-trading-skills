#!/usr/bin/env python3
"""Run all Python scripts in the hermes/scripts directory and save outputs."""
import os, sys, subprocess, json
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent
LOGS_DIR = SCRIPTS_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

def write_error_log(script_path: Path, name: str, message: str) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log = LOGS_DIR / f"{script_path.stem}_{ts}.log"
    with open(log, "w", encoding="utf-8") as f:
        f.write(f"=== {name} ===\nExit: -1\n\nERROR:\n{message}\n")
    return log

def run_script(script_path: Path) -> dict:
    name = script_path.name
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True, text=True, timeout=30, cwd=str(SCRIPTS_DIR)
        )
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log = LOGS_DIR / f"{script_path.stem}_{ts}.log"
        with open(log, "w", encoding="utf-8") as f:
            f.write(f"=== {name} ===\nExit: {proc.returncode}\n\nSTDOUT:\n{proc.stdout or '(none)'}\nSTDERR:\n{proc.stderr or '(none)'}\n")
        return {"script": name, "exit_code": proc.returncode, "log": str(log)}
    except subprocess.TimeoutExpired as e:
        log = write_error_log(script_path, name, "Timeout after 30 seconds")
        return {"script": name, "error": str(e), "exit_code": -1, "log": str(log)}
    except Exception as e:
        log = write_error_log(script_path, name, str(e))
        return {"script": name, "error": str(e), "exit_code": -1, "log": str(log)}

def main():
    KEY_SCRIPTS = ["check_time.py", "check_positions.py", "check_orders.py",
                   "crypto-movers-scanner.py", "stock-gapper-trader.py",
                   "trade-outcome-tracker.py", "scanner-performance.py"]
    results = [run_script(SCRIPTS_DIR / s) for s in KEY_SCRIPTS if (SCRIPTS_DIR / s).exists()]
    summary = LOGS_DIR / f"loop_{datetime.now().strftime('%Y%m%d')}.json"
    with open(summary, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Ran {len(results)} scripts. Summary: {summary}")
    for r in results:
        status = "OK" if r.get("exit_code") == 0 else f"ERR({r.get('error') or r.get('exit_code')})"
        print(f"  {r['script']}: {status}")

if __name__ == "__main__":
    sys.exit(main())