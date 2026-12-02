#!/usr/bin/env python3
"""
dry_run_all.py — DRY RUN harness for all live trading scalpers.

Loads each scalper module, monkeypatches every order-submission entry point to
RECORD the intended order instead of sending it to the broker, then executes the
script's full cycle (market clock -> scanner -> position sync -> entry/exit/stop
decision logic). Nothing touches the broker and NO state file is persisted.

Usage:
    python dry_run_all.py [ruthless1|ruthless2|crypto|moomoo|all]
"""
import sys
import os
import time
import importlib.util
from datetime import datetime, timezone

SCRIPTS = r"C:\Users\germi\AppData\Local\hermes\scripts"
sys.path.insert(0, SCRIPTS)
os.chdir(SCRIPTS)


def load_module(name, path):
    # Namespaced module key: a scalper named "moomoo" MUST NOT shadow the real
    # moomoo SDK package its own `from moomoo import ...` needs.
    mod_name = "drymod_" + name
    spec = importlib.util.spec_from_file_location(mod_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


RECORD = {}


def make_record(name):
    def _rec(*args, **kwargs):
        RECORD.setdefault(name, []).append({"fn": name, "kwargs": kwargs})
        print(f"[DRY:{name}] {kwargs}")
        return {"id": f"DRY-{name}-{len(RECORD[name])}", "status": "accepted"}
    _rec.__name__ = f"dry_{name}"
    return _rec


def patch_alpaca_scalper(mod, name):
    """Patch every order fn on an Alpaca stock/crypto scalper + persist fns."""
    for fn in ["place_limit_buy", "place_limit_sell", "place_market_sell",
               "place_trailing_stop", "place_stop_limit", "place_limit_order"]:
        if hasattr(mod, fn):
            setattr(mod, fn, make_record(f"{name}.{fn}"))
    # READ-ONLY: never persist state during a dry run (phantom positions,
    # inflated trades otherwise land in the real scalper state file).
    for sf in ["save_state", "save_state_file"]:
        if hasattr(mod, sf):
            setattr(mod, sf, lambda state, _f=sf: None)


def patch_moomoo_scalper(mod, name):
    """Patch moomoo SDK place_order at class level + persist fns to no-op."""
    try:
        import moomoo
    except Exception as e:
        print(f"[!] could not import moomoo SDK: {e}")
        return
    def _dry_place_order(self, *args, **kwargs):
        RECORD.setdefault(name, []).append({"fn": name + ".place_order", "kwargs": kwargs})
        print(f"[DRY:{name}.place_order] {kwargs}")
        return (0, [])  # RET_OK = 0
    moomoo.OpenSecTradeContext.place_order = _dry_place_order
    for sf in ["save_state", "save_state_file"]:
        if hasattr(mod, sf):
            setattr(mod, sf, lambda state, _f=sf: None)


def run(target, path, kind):
    print(f"\n{'='*70}\nDRY RUN: {target} ({os.path.basename(path)})\n{'='*70}")
    t0 = time.time()
    mod = load_module(target, path)
    if kind == "moomoo":
        patch_moomoo_scalper(mod, target)
    else:
        patch_alpaca_scalper(mod, target)
    try:
        if hasattr(mod, "execute_cycle"):
            mod.execute_cycle()
        elif hasattr(mod, "main"):
            mod.main()
    except SystemExit as e:
        print(f"(dry) exited code={e}")
    except Exception:
        import traceback; traceback.print_exc()
    dt = time.time() - t0
    placed = RECORD.get(target, [])
    print(f"\n[{target}] finished in {dt:.1f}s | orders recorded (stubbed): {len(placed)}")
    return placed


def main():
    target = (sys.argv[1] if len(sys.argv) > 1 else "all").lower()
    jobs = {
        "ruthless1": ("ruthless-momentum-scalper.py", "stock"),
        "ruthless2": ("ruthless-momentum-scalper-acct2.py", "stock"),
        "crypto": ("crypto-ruthless-scalper.py", "stock"),
        "moomoo": ("moomoo-ruthless-scalper.py", "moomoo"),
    }
    order = list(jobs) if target == "all" else ([target] if target in jobs else None)
    if not order:
        print("usage: --target ruthless1|ruthless2|crypto|moomoo|all")
        return 1
    results = {}
    for name in order:
        path = os.path.join(SCRIPTS, jobs[name][0])
        try:
            results[name] = run(name, path, jobs[name][1])
        except Exception:
            import traceback; traceback.print_exc()
            results[name] = []
    print("\n" + "=" * 70)
    print("DRY RUN COMPLETE — SUMMARY (no real orders; state files untouched)")
    print("=" * 70)
    for name in order:
        print(f"  {name:12s}: {len(results.get(name, []))} order(s) would have been placed (stubbed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
