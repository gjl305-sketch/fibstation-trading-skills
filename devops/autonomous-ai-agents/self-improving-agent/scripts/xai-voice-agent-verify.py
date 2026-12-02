#!/usr/bin/env python3
"""
xAI Voice Agent Deployment Verification Script
Run after deployment to verify all components are in place and working.
"""

import os
import json
import subprocess
import sys

HERMES_HOME = os.environ.get("HERMES_HOME", r"C:\Users\germi\AppData\Local\hermes")
SCRIPTS_DIR = os.path.join(HERMES_HOME, "scripts")

def check_file(path, min_size=0):
    """Check file exists and has content."""
    full = os.path.join(SCRIPTS_DIR, path)
    if not os.path.exists(full):
        return False, f"MISSING: {path}"
    size = os.path.getsize(full)
    if size < min_size:
        return False, f"TOO SMALL ({size}B): {path}"
    return True, f"OK ({size}B): {path}"

def check_env_var(var):
    """Check environment variable is set."""
    val = os.environ.get(var)
    if not val:
        return False, f"NOT SET: {var}"
    return True, f"SET: {var}={val[:10]}..."

def run_test():
    """Run the voice agent with test key."""
    if not os.environ.get("XAI_API_KEY"):
        return False, "XAI_API_KEY not set - cannot run test"
    
    try:
        result = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS_DIR, "xai_simple_voice_agent.py")],
            capture_output=True, text=True, timeout=60
        )
        if result.returncode != 0:
            return False, f"Exit {result.returncode}: {result.stderr[:200]}"
        if "Success!" not in result.stdout:
            return False, f"No success message: {result.stdout[:200]}"
        return True, "Test run OK - audio generated"
    except subprocess.TimeoutExpired:
        return False, "Test timed out (60s)"
    except Exception as e:
        return False, f"Test error: {e}"

def main():
    print("=" * 60)
    print("xAI Voice Agent Deployment Verification")
    print("=" * 60)
    
    all_ok = True
    
    # 1. Core files
    print("\n📁 Core Files:")
    for f, min_size in [
        ("xai_simple_voice_agent.py", 5000),
        ("xai_voice_agent.py", 5000),
        ("pipecat_market_voice_agent.py", 5000),
        ("XAI_VOICE_SYSTEM_PROMPT.md", 5000),
        ("xai_cron_jobs.json", 1000),
    ]:
        ok, msg = check_file(f, min_size)
        print(f"  {'✅' if ok else '❌'} {msg}")
        all_ok = all_ok and ok
    
    # 2. Fixed scripts (hardcoded symbols removed)
    print("\n🔧 Fixed Scripts (no hardcoded symbols):")
    for f in [
        "multi_broker_stream.py",
        "live-data-feed.py", 
        "insider_pulse_engine.py",
    ]:
        ok, msg = check_file(f)
        print(f"  {'✅' if ok else '❌'} {msg}")
        all_ok = all_ok and ok
    
    # 3. Profile personal.md files
    print("\n👤 Agent Personal Files:")
    agents_dir = os.path.join(HERMES_HOME, "agents")
    for profile in ["default", "hermes-trading", "moomoo-stocks", "tradier"]:
        path = os.path.join(agents_dir, profile, "personal.md")
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"  ✅ OK ({size}B): agents/{profile}/personal.md")
        else:
            print(f"  ❌ MISSING: agents/{profile}/personal.md")
            all_ok = False
    
    # 4. Cron config
    print("\n⏰ Cron Configuration:")
    ok, msg = check_file("xai_cron_jobs.json", 500)
    print(f"  {'✅' if ok else '❌'} {msg}")
    all_ok = all_ok and ok
    
    if ok:
        with open(os.path.join(SCRIPTS_DIR, "xai_cron_jobs.json")) as f:
            cron_jobs = json.load(f)
        print(f"  📋 {len(cron_jobs)} cron jobs defined")
        for job in cron_jobs:
            print(f"     {job['profile']}: {job['schedule']} -> {job['script']}")
    
    # 5. Environment
    print("\n🔑 Environment:")
    for var in ["XAI_API_KEY", "XAI_AGENT_ID", "PHONE_NUMBER"]:
        ok, msg = check_env_var(var)
        print(f"  {'✅' if ok else '❌'} {msg}")
        all_ok = all_ok and ok
    
    # 6. Audio cache dir
    print("\n🎵 Audio Cache:")
    audio_dir = os.path.join(HERMES_HOME, "audio_cache")
    if os.path.exists(audio_dir):
        files = [f for f in os.listdir(audio_dir) if f.endswith(".ogg")]
        print(f"  ✅ EXISTS: {audio_dir} ({len(files)} .ogg files)")
    else:
        print(f"  ⚠️  MISSING (will be created on first run): {audio_dir}")
    
    # 7. Optional test run
    print("\n🧪 Test Run (requires XAI_API_KEY):")
    if os.environ.get("XAI_API_KEY"):
        ok, msg = run_test()
        print(f"  {'✅' if ok else '❌'} {msg}")
        all_ok = all_ok and ok
    else:
        print("  ⏭️  SKIPPED: XAI_API_KEY not set")
    
    # Summary
    print("\n" + "=" * 60)
    if all_ok:
        print("✅ ALL CHECKS PASSED -- Deployment verified")
        return 0
    else:
        print("❌ SOME CHECKS FAILED -- Review output above")
        return 1

if __name__ == "__main__":
    sys.exit(main())