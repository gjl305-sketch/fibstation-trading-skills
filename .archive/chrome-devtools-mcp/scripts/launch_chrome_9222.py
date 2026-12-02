"""Launch Chrome on debug port 9222 for chrome-devtools-mcp.

Usage:
    python C:\\Users\\germi\\AppData\\Local\\hermes\\skills\\devops\\chrome-devtools-mcp\\scripts\\launch_chrome_9222.py

Side effects:
- Kills any existing Chrome process bound to port 9222
- Launches a new Chrome with --remote-debugging-port=9222
- Profile dir: C:\\Users\\germi\\AppData\\Local\\hermes\\chrome-remote-profile
- Logs written to: C:\\Users\\germi\\AppData\\Local\\hermes\\chrome-debug.log

Verified 2026-07-25 against Chrome 150.0.7871.186.
"""
import os
import socket
import subprocess
import sys
import time

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE_DIR = r"C:\Users\germi\AppData\Local\hermes\chrome-remote-profile"
LOG_FILE = r"C:\Users\germi\AppData\Local\hermes\chrome-debug.log"
DEBUG_PORT = 9222


def kill_existing_9222():
    """Kill any process bound to port 9222 (don't blindly kill chrome.exe)."""
    cmd = (
        "powershell -Command \"Get-NetTCPConnection -LocalPort 9222 "
        "-ErrorAction SilentlyContinue | ForEach-Object { "
        "Stop-Process -Id $_.OwningProcess -Force }\""
    )
    subprocess.run(cmd, shell=True, capture_output=True)
    time.sleep(2)


def wait_for_port(host, port, timeout=10):
    """Block until host:port is listening or timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def main():
    os.makedirs(PROFILE_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    print(f"[launch_chrome_9222] killing existing Chrome on :{DEBUG_PORT}")
    kill_existing_9222()

    args = [
        CHROME,
        f"--remote-debugging-port={DEBUG_PORT}",
        "--remote-allow-origins=*",
        "--no-first-run",
        "--no-default-browser-check",
        f"--user-data-dir={PROFILE_DIR}",
    ]
    print(f"[launch_chrome_9222] launching: {' '.join(args)}")
    with open(LOG_FILE, "a") as logf:
        subprocess.Popen(
            args,
            stdout=logf,
            stderr=logf,
            creationflags=0x00000008,  # DETACHED_PROCESS
        )

    print(f"[launch_chrome_9222] waiting for :{DEBUG_PORT} to be listening")
    if wait_for_port("127.0.0.1", DEBUG_PORT, timeout=15):
        print(f"[launch_chrome_9222] OK: Chrome should be at http://127.0.0.1:{DEBUG_PORT}")
        # Probe the debug endpoint
        try:
            import urllib.request
            with urllib.request.urlopen(f"http://127.0.0.1:{DEBUG_PORT}/json/version", timeout=5) as u:
                body = u.read().decode()
                print(f"[launch_chrome_9222] debug endpoint: {body[:200]}")
        except Exception as e:
            print(f"[launch_chrome_9222] debug endpoint probe failed: {e}")
        return 0
    else:
        print(f"[launch_chrome_9222] FAIL: :{DEBUG_PORT} not listening within 15s")
        return 1


if __name__ == "__main__":
    sys.exit(main())
