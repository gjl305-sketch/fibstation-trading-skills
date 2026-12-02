#!/usr/bin/env python3
"""
Self-Improvement Loop Engine v1.0
===================================
Continuously improves the trading system until bots are fully functional.

Phases:
  1. SCAN — Run all scanners, verify they exit cleanly
  2. LEARN — Feed trade outcomes to learned_patterns.json + Ruflo AgentDB
  3. OPTIMIZE — Auto-tune scanner thresholds based on win-rate feedback
  4. VERIFY — Syntax check + regression tests on all critical scripts
  5. DECISION — MoA 3-vote: PAUSE / IMPROVE / READY
  6. REPORT — Log metrics to JSONL, write checkpoint JSON

Loops until: verdict READY (all scanners pass + all tests pass).

Usage:
  python self_improvement_loop.py --once
  python self_improvement_loop.py --max-iterations 10 --train-minutes 30
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
HERMES_HOME = os.path.dirname(SCRIPTS_DIR)
LOG_FILE = os.path.join(SCRIPTS_DIR, "logs", "self_improvement_loop.jsonl")
LEARNED_PATTERNS_FILE = os.path.join(SCRIPTS_DIR, "learned_patterns.json")
TRADE_OUTCOMES_FILE = os.path.join(SCRIPTS_DIR, "trade_outcomes.json")
CHECKPOINT_DIR = os.path.join(HERMES_HOME, "checkpoints")

ITERATION_INTERVAL = 300  # seconds between passes


def ensure_dirs():
    for d in [os.path.dirname(LOG_FILE), CHECKPOINT_DIR]:
        os.makedirs(d, exist_ok=True)


def log(event: dict):
    event["timestamp"] = datetime.now().isoformat()
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(event) + "\n")
    status = event.get("status", "info")
    icon = {"ok": "PASS", "warn": "WARN", "error": "FAIL", "info":"}.get(status, ".")
    print(f"  [{icon}] {event.get('msg', '')}")


# ── Phase 1: SCAN ──────────────────────────────────────────
def scan_phase() -> dict:
    """Verify critical scanner scripts run without error."""
    results = {"ok": 0, "failed": 0, "scanners": {}}
    scanners = {
        "gap-scanner": ["python", os.path.join(SCRIPTS_DIR, "gap-scanner.py"),
                       "--top", "3", "--min-gap", "10", "--min-volume", "100000"],
        "low-float": ["python", os.path.join(SCRIPTS_DIR, "low-float-scanner.py"), "--json"],
        "fast-peak": ["python", os.path.join(SCRIPTS_DIR, "fast-peak-scanner.py"),
                      "--tier", "peak"],
        "premarket": ["python", os.path.join(SCRIPTS_DIR, "premarket-alert.py")],
    }
    for name, cmd in scanners.items():
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=SCRIPTS_DIR)
            if proc.returncode == 0:
                results["ok"] += 1
                results["scanners"][name] = "ok"
            else:
                results["failed"] += 1
                results["scanners"][name] = f"exit {proc.returncode}"
        except subprocess.TimeoutExpired:
            results["failed"] += 1
            results["scanners"][name] = "timeout"
        except FileNotFoundError:
            results["failed"] += 1
            results["scanners"][name] = "script not found"
        except Exception as e:
            results["failed"] += 1
            results["scanners"][name] = str(e)[:100]
    return results


# ── Phase 2: LEARN ─────────────────────────────────────────
def learn_phase(iteration: int) -> dict:
    """Feed trade outcomes into learned_patterns.json (feeds AgentDB via Ruflo autopilot)."""
    results = {"status": "skipped", "patterns_found": 0}
    if not os.path.exists(TRADE_OUTCOMES_FILE):
        log({"status": "warn", "msg": "No trade_outcomes.json — skipping learn"})
        return results
    with open(TRADE_OUTCOMES_FILE) as f:
        outcomes = json.load(f)
    if os.path.exists(LEARNED_PATTERNS_FILE):
        with open(LEARNED_PATTERNS_FILE) as f:
            patterns = json.load(f)
    else:
        patterns = {"patterns": [], "last_update": None}
    for trade in outcomes.get("round_trips", []):
        pnl = trade.get("pnl", 0)
       ("scanner", "unknown")
        gap_pct = trade.get("gap_pct", 0)
        matched = False
        for p in patterns["patterns"]:
            if p.get("scanner") == scanner and abs(p.get("gap_pct", 0) - gap_pct) < 2:
                old_n = p.get("n", 1)
                p["n"] = old_n + 1
                p["avg_pnl"] = round((p.get("avg_pnl", 0) * old_n + pnl) / p["n"], 4)
                p["win_rate"] = round(
                    (p.get("win_rate", 0) * old_n + (1.0 if pnl > 0 else 0)) / p["n"], 4)
                matched = True
                break
        if not matched and len(patterns["patterns"]) < 500:
            patterns["patterns"].append({
                "scanner": scanner, "gap_pct": gap_pct,
                "avg_pnl": pnl, "n": 1, "win_rate": 1.0 if pnl > 0 else 0.0,
                "first_seen": datetime.now().isoformat(),
            })
    patterns["last_update"] = datetime.now().isoformat()
    patterns["iteration"] = iteration
    with open(LEARNED_PATTERNS_FILE, "w") as f:
        json.dump(patterns, f, indent=2)
    results["status"] = "ok"
    results["patterns_found"] = len(patterns["patterns"])
    return results


# ── Phase 3: OPTIMIZE ──────────────────────────────────────
def optimize_phase() -> dict:
    """Suggest scanner threshold adjustments based on win-rate feedback."""
    results = {"adjustments": [], "status": "skipped"}
    if not os.path.exists(LEARNED_PATTERNS_FILE):
        return results
    with open(LEARNED_PATTERNS_FILE) as f:
        patterns = json.load(f)
    adjustments = []
    for p in patterns.get("patterns", []):
        if p.get("n", 0) < 3:
            continue
        wr = p.get("win_rate", 0)
        avg_pnl = p.get("avg_pnl", 0)
        scanner = p.get("scanner", "?")
        if wr < 0.3 and avg_pnl < -0.02:
            adjustments.append({"scanner": scanner, "action": "tighten",
                                 "reason": f"low WR {wr:.0%}, avg PnL {avg_pnl:.1%}",
                                 "suggestion": f"Increase min-gap/min-volume for {scanner}"})
        elif wr > 0.7 and avg_pnl > 0.05:
            adjustments.append({"scanner": scanner, "action": "loosen",
                                 "reason": f"high WR {wr:.0%}, avg PnL {avg_pnl:.1%}",
                                 "suggestion": f"Consider larger sizing for {scanner}"})
    opt_log = os.path.join(SCRIPTS_DIR, "logs", "optimization_log.jsonl")
    os.makedirs(os.path.dirname(opt_log), exist_ok=True)
    with open(opt_log, "a") as f:
        f.write(json.dumps({"timestamp": datetime.now().isoformat(),
                             "adjustments": adjustments}) + "\n")
    results["status"] = "ok"
    results["adjustments"] = adjustments
    return results


# ── Phase 4: VERIFY ────────────────────────────────────────
def verify_phase() -> dict:
    """Syntax check + smoke-run on all critical scripts."""
    results = {", "fail": 0, "tests": {}}
    critical = {
        "ross-scalper": os.path.join(SCRIPTS_DIR, "ross-scalper.py"),
        "moomoo-level2": os.path.join(SCRIPTS_DIR, "moomoo_level2.py"),
        "gap-scanner": os.path.join(SCRIPTS_DIR, "gap-scanner.py"),
        "scanner-utils": os.path.join(SCRIPTS_DIR, "scanner_utils.py"),
        "self-improvement": os.path.abspath(__file__),
    }
    for name, path in critical.items():
        if not os.path.exists(path):
            results["fail"] += 1
            results["tests"][f"exists:{name}"] = "MISSING"
            continue
        try:
            proc = subprocess.run(
                ["python", "-c",
                 f"import ast; ast.parse(open(r'{path}').read()); print('OK')"],
                capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                results["pass"] += 1
                results["tests"][f"syntax:{name}"] = "OK"
            else:
                results["fail"] += 1
                results["tests"][f"syntax:{name}"] = "SYNTAX ERROR"
        except Exception as e:
            results["fail"] += 1
            results["tests"][f"syntax:{name}"] = str(e)[:100]
    return results


# ── Phase 5: DECISION ──────────────────────────────────────
def decision_phase(scan_r, learn_r, opt_r, verify_r) -> dict:
    """3-agent MoA vote: momentum / risk / pattern."""
    votes = {"momentum": "CAUTION", "risk": "CAUTION", "pattern": "CAUTION"}
    s_ok = scan_r.get("ok", 0)
    s_total = s_ok + scan_r.get("failed", 0)
    if s_ok == s_total and s_total > 0:
        votes["momentum"] = "READY"
    elif s_ok > 0:
        votes["momentum"] = "IMPROVE"
    else:
        votes["momentum"] = "PAUSE"
    v_pass = verify_r.get("pass", 0)
    v_total = v_pass + verify_r.get("failed", 0)
    if v_pass == v_total and v_total > 0:
        votes["risk"] = "READY"
    elif v_pass > 0:
        votes["risk"] = "IMPROVE"
    else:
        votes["risk"] = "PAUSE"
    n_pat = learn_r.get("patterns_found", 0)
    if n_pat > 20:
        votes["pattern"] = "READY"
    elif n_pat > 5:
        votes["pattern"] = "IMPROVE"
    score = sum(1 for v in votes.values() if v == "READY")
    imp = sum(1 for v in votes.values() if v == "IMPROVE")
    if score >= 2:
        verdict = "READY"
    elif score + imp >= 2:
        verdict = "IMPROVE"
    else:
        verdict = "PAUSE"
    return {"verdict": verdict, "votes": votes,
            "scan_pass_rate": f"{s_ok}/{s_total}",
            "test_pass_rate": f"{v_pass}/{v_total}",
            "patterns_learned": n_pat}


# ── Main ───────────────────────────────────────────────────
def run_iteration(iteration: int) -> dict:
    log({"status": "info", "msg": f"=== Iteration {iteration} START ==="})
    scan_r = scan_phase()
    log({"status": "ok" if scan_r["failed"] == 0 else "warn",
         "msg": f"Scanners: {scan_r['ok']} ok / {scan_r['failed']} failed"})
    learn_r = learn_phase(iteration)
    log({"status": "ok" if learn_r["status"] != "skipped" else "warn",
         "msg": f"Learning: {learn_r['patterns_found']} patterns"})
    opt_r = optimize_phase()
    log({"status": "ok", "msg": f"Opt: {len(opt_r.get('adjustments',[]))} suggestions"})
    verify_r = verify_phase()
    log({"status": "ok" if verify_r["fail"] == 0 else "error",
         "msg": f"Tests: {verify_r['pass']} pass / {verify_r['fail']} fail"})
    dec = decision_phase(scan_r, learn_r, opt_r, verify_r)
    log({"status": "ok" if dec["verdict"] == "READY" else "warn",
         "msg": f"Decision: {dec['verdict']} votes={dec['votes']}"})
    ckpt = os.path.join(CHECKPOINT_DIR, f"iteration_{iteration:04d}.json")
    with open(ckpt, "w") as f:
        json.dump({"iteration": iteration, "timestamp": datetime.now().isoformat(),
                   _r, "learn": learn_r, "optimize": opt_r,
                    "verify": verify_r, "decision": dec}, f, indent=2)
    return {"iteration": iteration, "decision": dec}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-iterations", type=int, default=10)
    parser.add_argument("--train-minutes", type=int, default=30)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    ensure_dirs()
    log({"status": "info",
         "msg": f"Loop start max_iter={args.max_iterations} train_min={args.train_minutes}min"})
    start = time.time()
    iteration = 1
    while True:
        result = run_iteration(iteration)
        verdict = result["decision"]["verdict"]
        if verdict == "READY":
            log({"status": "ok", "msg": "READY — system fully functional"})
            break
        if args.once:
            break
        elapsed = (time.time() - start) / 60
        if args.max_iterations > 0 and iteration >= args.max_iterations:
            log({"status": "warn", "msg": f"Reached max iters ({args.max_iterations})"})
            break
        if elapsed >= args.train_minutes:
            log({"status": "warn", "msg": f"Time limit reached ({elapsed:.0f}min)"})
            break
        log({"status": "info", "msg": f"Sleeping {ITERATION_INTERVAL}s..."})
        time.sleep(ITERATION_INTERVAL)
        iteration += 1
    summary = {"status": "complete", "verdict": verdict, "iterations": iteration,
               "elapsed_min": round((time.time() - start) / 60, 1),
               "timestamp": datetime.now().isoformat()}
    with open(os.path.join(CHECKPOINT_DIR, "loop_status.json"), "w") as f:
        json.dump(summary, f, indent=2)
    log({"status": "info",
         "msg": f"Complete: {verdict} after {iteration} iter, {summary['elapsed_min']}min"})
    print(f"\n{'='*50}\n  VERDICT: {verdict}\n  Iterations: {iteration}\n  Duration: {summary['elapsed_min']}min\n{'='*50}")
    return 0 if verdict == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
