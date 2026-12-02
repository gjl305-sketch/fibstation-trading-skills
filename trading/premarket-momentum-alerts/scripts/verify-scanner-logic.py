#!/usr/bin/env python3
"""
verify-scanner-logic.py — Ad-hoc verification for premarket-alert.py

Imports the actual premarket-alert.py module and exercises score_setup()
with controlled mock data to verify:
  - Correct TradingView column indices (float=7, rel_vol=8)
  - Scoring thresholds (micro float, massive vol, strong move)
  - Rejection paths (high float, low volume, weak momentum)

Usage:
  python scripts/verify-scanner-logic.py

Exit code: 0 = all passed, 1 = any failed
"""
import sys, os

PROBE = os.path.abspath(
    os.path.expanduser(
        "~/AppData/Local/hermes/scripts"
    )
)
sys.path.insert(0, PROBE)

import importlib.util
spec = importlib.util.spec_from_file_location(
    "premarket_alert",
    os.path.join(PROBE, "premarket-alert.py"),
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_basics():
    assert mod.QUALITY["float_max"] == 10_000_000
    assert mod.QUALITY["min_change_pct"] == 10
    assert mod.QUALITY["relative_vol_min"] == 5.0
    print("  [ok] Constants correct")


def test_micro_float_scoring():
    """3M float, 18x vol, +35% move = micro float + massive vol + strong."""
    row = ["UPC", 13.14, 35.0, 3.5, 50e6, 500_000, "Unit Corp",
           3_000_000,   # 7: float_shares = 3M (micro)
           18.0,        # 8: rel_vol = 18x (massive)
           1_200_000]   # 9: avg_vol (should NOT be read as float)
    score, reasons = mod.score_setup(row)
    assert score >= 75, f"Score should be >=75, got {score}"
    assert any("MICRO" in r for r in reasons), f"Missing MICRO FLOAT: {reasons}"
    assert any("MASSIVE" in r for r in reasons), f"Missing MASSIVE VOL: {reasons}"
    print(f"  [ok] Micro float (3M, 18x, +35%): score={score}")


def test_high_float_rejection():
    """Float >10M should score 0."""
    row = ["BIG", 20.0, 25.0, 5.0, 1e9, 1_000_000, "Big Inc",
           25_000_000,  # 7: float too high
           8.0,
           5_000_000]
    score, reasons = mod.score_setup(row)
    assert score == 0, f"High float should score 0, got {score}"
    assert any("float too high" in r.lower() for r in reasons)
    print("  [ok] High float rejection")


def test_low_volume_rejection():
    """rel_vol < 5x should score 0."""
    row = ["LOWV", 5.0, 30.0, 1.5, 100e6, 100_000, "Low Vol Inc",
           3_000_000,
           2.0,         # 8: rel_vol < 5
           1_000_000]
    score, reasons = mod.score_setup(row)
    assert score == 0, f"Low vol should score 0, got {score}"
    assert any("volume too low" in r.lower() for r in reasons)
    print("  [ok] Low volume rejection")


def test_weak_momentum_rejection():
    """change < 10% should score 0."""
    row = ["WEAK", 5.0, 5.0, 0.25, 100e6, 200_000, "Weak Inc",
           3_000_000,
           12.0,
           1_000_000]
    score, reasons = mod.score_setup(row)
    assert score == 0, f"Weak momentum should score 0, got {score}"
    assert any("weak momentum" in r.lower() for r in reasons)
    print("  [ok] Weak momentum rejection")


def main():
    print("=== verify-scanner-logic.py ===")
    tests = [
        ("Basics", test_basics),
        ("Micro float scoring", test_micro_float_scoring),
        ("High float rejection", test_high_float_rejection),
        ("Low volume rejection", test_low_volume_rejection),
        ("Weak momentum rejection", test_weak_momentum_rejection),
    ]
    passed = 0
    for name, fn in tests:
        print(f"  Test: {name}")
        try:
            fn()
            passed += 1
        except AssertionError as e:
            print(f"    FAIL: {e}")
        except Exception as e:
            import traceback
            print(f"    ERROR: {type(e).__name__}: {e}")
            traceback.print_exc()
    total = len(tests)
    print(f"\n  {passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
