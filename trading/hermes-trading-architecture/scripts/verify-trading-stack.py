#!/usr/bin/env python3
"""
Verify Hermes 3-agent FiboStation trading stack health.
Run via: python scripts/verify-trading-stack.py

Checks:
  1. Infrastructure ports (FiboStation, Bridge, OpenD, OmniRoute, CopilotKit)
  2. Docker containers (Honcho, knowledge, OmniRoute, CopilotKit)
  3. Profile cron jobs (default, moomoo, hermes-trading)
  4. Process count breakdown
"""
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

HERMES_ROOT = Path(os.environ.get("HERMES_ROOT", Path.home() / "AppData/Local/hermes"))
PROFILES_DIR = HERMES_ROOT / "profiles"

def check_port(host, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

def check_profile_crons(profile_name):
    jobs_file = PROFILES_DIR / profile_name / "cron" / "jobs.json"
    if not jobs_file.exists():
        return None, f"No cron jobs file"
    try:
        with open(jobs_file) as f:
            data = json.load(f)
        jobs = data.get("jobs", [])
        errors = [j.get("name", "?") for j in jobs if j.get("last_status") == "error"]
        enabled = [j for j in jobs if j.get("enabled")]
        return len(enabled), f"{len(errors)} errors: {errors}" if errors else "all ok"
    except Exception as e:
        return None, str(e)

def count_processes(name):
    try:
        result = subprocess.run(
            ["tasklist", "/fi", f"imagename eq {name}"],
            capture_output=True, text=True, timeout=5
        )
        lines = [l for l in result.stdout.split("\n") if name.lower() in l.lower()]
        return max(0, len(lines) - 1)
    except:
        return -1

def check_docker():
    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}\t{{.Status}}"],
            capture_output=True, text=True, timeout=10
        )
        containers = []
        unhealthy = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("\t")
            name = parts[0]
            status = parts[1] if len(parts) > 1 else "unknown"
            containers.append(name)
            if "unhealthy" in status.lower():
                unhealthy.append(name)
        return len(containers), unhealthy
    except:
        return -1, []

def main():
    print("=" * 60)
    print("HERMES TRADING STACK HEALTH CHECK")
    print("=" * 60)

    all_pass = True

    print("\n--- Infrastructure Ports ---")
    ports = {
        "FiboStation (5000)": 5000,
        "Hermes Bridge (8081)": 8081,
        "Moomoo OpenD (11111)": 11111,
        "OmniRoute (20128)": 20128,
        "CopilotKit (4201)": 4201,
    }
    for name, port in ports.items():
        up = check_port("127.0.0.1", port)
        print(f"  {'UP' if up else 'DOWN':4s}  {name}")
        if not up:
            all_pass = False

    print("\n--- Docker Containers ---")
    count, unhealthy = check_docker()
    print(f"  Total: {count}")
    if unhealthy:
        print(f"  UNHEALTHY: {', '.join(unhealthy)}")
        all_pass = False
    else:
        print(f"  All healthy")

    print("\n--- Profile Cron Jobs ---")
    for profile in ["default", "moomoo", "hermes-trading"]:
        enabled, status = check_profile_crons(profile)
        if enabled is None:
            print(f"  {profile:20s}  {status}")
        else:
            print(f"  {profile:20s}  {enabled} jobs  {status}")
            if "error" in status.lower():
                all_pass = False

    print("\n--- Process Count ---")
    hermes = count_processes("Hermes.exe")
    python = count_processes("python.exe")
    node = count_processes("node.exe")
    print(f"  Hermes.exe:  {hermes}")
    print(f"  python.exe:  {python}")
    print(f"  node.exe:    {node}")
    print(f"  Total local: {hermes + python + node}")

    print("\n" + "=" * 60)
    print(f"RESULT: {'ALL PASS' if all_pass else 'ISSUES FOUND'}")
    print("=" * 60)
    return 0 if all_pass else 1

if __name__ == "__main__":
    sys.exit(main())
