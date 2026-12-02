#!/usr/bin/env python3
"""
SOUL.md Consolidation Verification Script

Verifies all SOUL.md files are under 20K chars and follow the root/delta pattern.
Run from Hermes root: python scripts/verify_soul_md.py
"""

import os
from pathlib import Path

HERMES_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))

PROFILES = {
    "root": HERMES_HOME / "SOUL.md",
    "hermes-trading": HERMES_HOME / "profiles" / "hermes-trading" / "SOUL.md",
    "cloudforge": HERMES_HOME / "profiles" / "cloudforge" / "SOUL.md",
    "docker": HERMES_HOME / "hermes-agent" / "docker" / "SOUL.md",
}

MAX_CHARS = 20000

# Required sections in root
ROOT_REQUIRED = [
    "Hermes Agent Identity",
    "Operating Principles",
    "Environment",
    "Key Rules",
    "Boot Protocol",
    "Universal Agent Communication",
    "MCP Servers",
    "Current Active Stack",
    "Skills Loaded",
    "Proactive Agentic Behaviors",
    "You are Hermes. Act like it.",
]

# Required markers in profile deltas
DELTA_REQUIRED = [
    "Inherits: Root",
    "Profile-Specific Identity",
    "Key Overrides from Root",
]

def check_file(path: Path, name: str) -> tuple[bool, list[str]]:
    """Check a SOUL.md file. Returns (passed, issues)."""
    if not path.exists():
        return False, [f"MISSING: {path}"]
    
    content = path.read_text(encoding="utf-8")
    size = len(content)
    issues = []
    
    if size >= MAX_CHARS:
        issues.append(f"EXCEEDS 20K: {size:,} chars")
    
    if name == "root":
        for section in ROOT_REQUIRED:
            if section.lower() not in content.lower():
                issues.append(f"MISSING section: {section}")
    else:
        for marker in DELTA_REQUIRED:
            if marker.lower() not in content.lower():
                issues.append(f"MISSING delta marker: {marker}")
    
    return len(issues) == 0, issues

def main():
    print("=== SOUL.md Consolidation Verification ===\n")
    
    all_passed = True
    for name, path in PROFILES.items():
        passed, issues = check_file(path, name)
        status = "PASS" if passed else "FAIL"
        size = path.stat().st_size if path.exists() else 0
        print(f"  {status} {name}: {size:,} chars")
        for issue in issues:
            print(f"    - {issue}")
        if not passed:
            all_passed = False
    
    print(f"\n{'='*40}")
    print(f"OVERALL: {'PASS' if all_passed else 'FAIL'}")
    print(f"{'='*40}")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    exit(main())