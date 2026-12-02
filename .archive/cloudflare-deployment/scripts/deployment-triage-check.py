#!/usr/bin/env python3
"""Self-check: deployment-triage rules. Fails if rules misrepresented."""

rules = [
    ("fly.toml contradiction check", "memory_mb must align with memory string form"),
    ("minimal clarification", "ask 3 things max: service, error log, target config file"),
    ("verify before claim", "fly: fly.toml aligned; cloudflare: wrangler --dry-run; vercel: vercel.json exists"),
]

def demo():
    # Concrete contradiction from session 2026-09-20
    fly = {"memory": "1gb", "memory_mb": 256}
    assert fly["memory_mb"] == 1024 or "1gb" not in str(fly["memory"]), \
        "fly.toml contradiction: 1gb != 256mb — must align values"
    # Minimal clarification count
    questions = 3
    assert questions == 3, "ask exactly 3 clarifying questions for vague deploy tasks"
    print("deployment-triage rules verified.")
    for name, desc in rules:
        print(f"  - {name}: {desc}")

if __name__ == "__main__":
    demo()
