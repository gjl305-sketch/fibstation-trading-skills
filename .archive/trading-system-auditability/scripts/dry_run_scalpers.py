#!/usr/bin/env python3
"""
dry_run_scalpers.py — generic DRY-RUN harness for trading scalpers.

Loads one (or all) live scalper modules, monkeypatches every order-placement
entry point to RECORD the intended order instead of sending it to the broker,
then runs the script's full cycle (market clock -> scanner -> position sync ->
entry/exit/stop decision). Live reads (clock, account, positions, scanner) still
hit the real paper/simulate endpoints so the decision path is exercised for
real; only WRITES (orders + state persistence) are stubbed.

CRITICAL PITFALL (learned 2026-08-03): a stub that returns a fake accepted/fill
response (e.g. moomoo `(0, [])` = RET_OK, or a dict with "status":"accepted")
tells the scalper its order FILED. Scalpers that persist `state` on fill will
then WRITE PHANTOM POSITIONS into their real state file (observed:
moomoo_scalper_state.json grew 355->918 bytes with RITR/HYFM/UPC that were never
bought). You MUST therefore also stub every `save_state`/`save_state_file`
function to no-op, or the dry run pollutes real broker-visible state.

Usage:
    python dry_run_scalpers.py [--target ruthless1|ruthless2|crypto|moomoo|all]
Point SCRIPTS at the live scripts dir. Add/remove job entries and the patch
helpers match the actual scalper API (function names vary per desk).
"""
import sys
import os
import time
import importlib.util

SCRIPTS = r"C:\Users\germi\AppData\Local\hermes\scripts"
sys.path.insert(0, SCRIPTS)
os.chdir(SCRIPTS)
os.environ["FORCE_SCAN_SOURCE"] = os.environ.get("FORCE_SCAN_SOURCE", "")

RECORD = {}  # target -> list of recorded (fn, kwargs)


def make_record(name):
    def _rec(*args, **kwargs):
        RECORD.setdefault(name, []).append({"fn": name, "args": args, "kwargs": kwargs})
        print(f"[DRY:{name}] {kwargs}")
        return {"id": f"DRY-{name}-{len(RECORD[name])}", "status": "accepted"}
    return _rec


def load_module(name, path):
    # Namespace the module key so loading a *scalper* never shadows the real
    # `moomoo` SDK package its own `from moomoo import ...` needs.
    mod_name = "drymod_" + name
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def patch_alpaca_scalper(mod, name):
    """Patch every order fn + state persistence on an Alpaca stock/crypto scalper."""
    for fn in ["place_limit_buy", "place_limit_sell", "place_market_sell",
               "place_trailing_stop", "place_stop_limit", "place_limit_order"]:
        if hasattr(mod, fn):
            setattr(mod, fn, make_record(f"{name}.{fn}"))
    # READ-ONLY: never persist state during a dry run (prevents phantom positions).
    for sf in ["save_state", "save_state_file"]:
        if hasattr(mod, sf):
            setattr(mod, sf, lambda state, _f=sf: None)


def patch_moomoo_scalper(mod, name):
    """Patch moomoo SDK place_order at the class level + save_state no-op."""
    try:
        import moomoo
    except Exception as e:
        print(f"[!] could not patch moomoo: {e}")
        return

    def _dry_place_order(self, *args, **kwargs):
        RECORD.setdefault(name, []).append({"fn": name + ".place_order", "args": args, "kwargs": kwargs})
        print(f"[DRY:{name}.place_order] {kwargs}")
        return (0, [])  # RET_OK = 0  <-- this tells the scalper the order FILED
    moomoo.OpenSecTradeContext.place_order = _dry_place_order
    if hasattr(mod, "save_state"):
        mod.save_state = lambda state: None
    if hasattr(mod, "save_state_file"):
        mod.save_state_file = lambda state: None


def run(path, target, patcher):
    print(f"\n{'='*70}\nDRY RUN: {target} ({os.path.basename(path)})\n{'='*70}")
    t0 = time.time()
    mod = load_module(target, path)
    patcher(mod, target)
    try:
        if hasattr(mod, "execute_cycle"):
            mod.execute_cycle()
        elif hasattr(mod, "main"):
            rc = mod.main()
            print(f"(dry) {target} main returned rc={rc}")
    except SystemExit as e:
        print(f"(dry) {target} exited code={e}")
    except Exception:
        import traceback; traceback.print_exc()
    placed = RECORD.get(target, [])
    print(f"[{target}] {time.time()-t0:.1f}s | orders recorded (stubbed): {len(placed)}")
    return placed


def main():
    target = (sys.argv[1] if len(sys.argv) > 1 else "all").lower()
    jobs = {
        "ruthless1": ("ruthless-momentum-scalper.py", patch_alpaca_scalper),
        "ruthless2": ("ruthless-momentum-scalper-acct2.py", patch_alpaca_scalper),
        "crypto": ("crypto-ruthless-scalper.py", patch_alpaca_scalper),
        "moomoo": ("moomoo-ruthless-scalper.py", patch_moomoo_scalper),
    }
    order = list(jobs) if target == "all" else ([target] if target in jobs else None)
    if order is None:
        print("usage: --target ruthless1|ruthless2|crypto|moomoo|all")
        return 1
    results = {}
    for name in order:
        try:
            results[name] = run(os.path.join(SCRIPTS, jobs[name][0]), name, jobs[name][1])
        except Exception:
            import traceback; traceback.print_exc()
            results[name] = []
    print("\n" + "=" * 70 + "\nDRY RUN COMPLETE — SUMMARY\n" + "=" * 70)
    for name in order:
        print(f"  {name:12s}: {len(results.get(name, []))} order(s) would have been placed (stubbed)")
    print("No real orders submitted. All account/clock/scanner reads are live.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
