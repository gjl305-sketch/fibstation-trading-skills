#!/usr/bin/env python3
"""
deploy-dashboard.py — Start the Hermes Trading Dashboard server.

Run: python3 deploy-dashboard.py
Then open: http://localhost:8765
"""
import subprocess, sys, os

HERMES_HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER_SCRIPT = os.path.join(HERMES_HOME, "scripts", "dashboard-server.py")

if not os.path.exists(SERVER_SCRIPT):
    print(f"ERROR: Server script not found at {SERVER_SCRIPT}")
    sys.exit(1)

print("Starting Hermes Trading Dashboard...")
print(f"  Server: {SERVER_SCRIPT}")
print(f"  URL:    http://localhost:8765")
print("")
print("Open in browser:")
print(f"  start \"\" \"C:\\Users\\germi\\Hermes Trading Dashboard.html\"")
print("")

try:
    subprocess.run([sys.executable, SERVER_SCRIPT], cwd=HERMES_HOME)
except KeyboardInterrupt:
    print("\nServer stopped.")