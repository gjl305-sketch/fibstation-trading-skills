"""Reusable verification harness for Hermes skill installs.

Drop-in script that future sessions can run after installing or upgrading a skill.
Checks:
  1. Skill resolves without ambiguity (single SKILL.md match)
  2. Top-level canonical md5
  3. All profiles have the upgraded skill (md5 match per-profile)
  4. Bundled scripts actually execute against real services (if a runner script is given)

Usage:
    python verify_skill_install.py <skill_name> [<runner_script_path>]

Examples:
    python verify_skill_install.py moomooapi
    python verify_skill_install.py moomooapi scripts/trade/get_accounts.py --json

Exits 0 on full success, 1 on any failure.
"""
import os
import subprocess
import sys
from pathlib import Path

if len(sys.argv) < 2:
    print("Usage: python verify_skill_install.py <skill_name> [<runner_script_path>]")
    sys.exit(2)

SKILL_NAME = sys.argv[1]
RUNNER_ARGS = sys.argv[2:]

HERMES_HOME = Path(os.environ.get("HERMES_HOME", r"C:\Users\germi\AppData\Local\hermes"))
SKILLS = HERMES_HOME / "skills"
PROFILES = HERMES_HOME / "profiles"
VENV_PY = r"C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe"

results = []


def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"EXC: {e}"
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def md5sum(p):
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command", f"(Get-FileHash '{p}' -Algorithm MD5).Hash"],
        capture_output=True, text=True, timeout=15,
    )
    return r.stdout.strip()


# --- 1. Top-level canonical ---
print("\n=== 1. Top-level canonical ===")
def top_skill():
    p = SKILLS / SKILL_NAME / "SKILL.md"
    if not p.is_file():
        return False, "SKILL.md missing"
    n = sum(1 for _, _, fs in os.walk(p.parent) for _ in fs)
    return True, f"md5={md5sum(p)[:8]} {n}f"
check(f"skills/{SKILL_NAME}/SKILL.md", top_skill)


def single():
    found = [str(s.parent) for s in SKILLS.rglob("SKILL.md")
             if f"name: {SKILL_NAME}" in s.read_text(encoding="utf-8")[:300]]
    return (True, "single") if len(found) == 1 else (False, f"{len(found)}: {found}")
check("single canonical copy", single)


# --- 2. Profile propagation ---
print("\n=== 2. Profile propagation ===")
canon_md5 = md5sum(SKILLS / SKILL_NAME / "SKILL.md") if (SKILLS / SKILL_NAME / "SKILL.md").is_file() else None

def prof_has(prof):
    p = PROFILES / prof / "skills" / SKILL_NAME / "SKILL.md"
    if not p.is_file():
        return False, "missing"
    got = md5sum(p)
    return (True, f"md5={got[:8]}") if canon_md5 and got == canon_md5 else (False, f"stale {got[:8]}")

if PROFILES.is_dir():
    for prof in sorted(os.listdir(PROFILES)):
        if not (PROFILES / prof / "skills").is_dir():
            continue
        check(f"{prof}/skills/{SKILL_NAME}", lambda p=prof: prof_has(p))


# --- 3. Bundled-script runtime ---
if RUNNER_ARGS:
    print("\n=== 3. Runtime (bundled script) ===")
    runner = SKILLS / SKILL_NAME / RUNNER_ARGS[0]
    args = [VENV_PY, str(runner), *RUNNER_ARGS[1:]]

    def runs():
        if not runner.is_file():
            return False, f"script not found: {runner}"
        r = subprocess.run(args, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return False, f"exit={r.returncode} stderr={r.stderr.strip()[:200]}"
        # Look for a JSON line in stdout
        import json
        for line in r.stdout.splitlines():
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    body = json.loads(line)
                    return True, f"OK ({len(r.stdout)} bytes, JSON parsed)"
                except json.JSONDecodeError:
                    pass
        return True, f"OK (exit 0, {len(r.stdout)} bytes, no JSON)"

    check(f"runner script: {' '.join(args[1:])}", runs)


# --- Summary ---
print("\n=== Summary ===")
n_pass = sum(1 for _, ok, _ in results if ok)
n_fail = len(results) - n_pass
print(f"  {n_pass}/{len(results)} passed, {n_fail} failed")
if n_fail:
    print("  FAILURES:")
    for n, ok, d in results:
        if not ok:
            print(f"    - {n}: {d}")
    sys.exit(1)
print("  All checks green.")
sys.exit(0)