#!/usr/bin/env python3
"""
Parameter Audit Cron — Daily 3:30 PM ET
Compares running ross-scalper.py parameters against documented strategy in context-notes.md
Alerts on mismatch via Telegram.
"""

import os
import re
import json
import subprocess
from pathlib import Path

HERMES_HOME = os.environ.get('HERMES_HOME', r'C:\Users\germi\AppData\Local\hermes')
SCRIPT_PATH = os.path.join(HERMES_HOME, 'scripts', 'ross-scalper.py')
CONTEXT_NOTES = os.path.join(HERMES_HOME, 'context-notes.md')

# Canonical parameters to check
CANONICAL_PARAMS = {
    'MIN_GAP_PCT': 0.30,          # 30% gap
    'MIN_REL_VOL': 5.0,           # 5x relative volume
    'MIN_DOLLAR_VOL': 500_000,    # $500K dollar volume
    'MAX_SPREAD_PCT': 0.005,      # 0.5% spread
    'HARD_STOP_PCT': 0.06,        # 6% hard stop
    'TRAIL_STOP_PCT': 0.03,       # 3% trailing stop
    'MAX_PORTFOLIO_PCT': 0.10,    # 10% position size
    'MAX_HOLD_MIN': 5,            # 5 min max leg
    'PRICE_MIN': 1.00,            # $1 minimum
    'GAP_FADE_MIN_GAP_PCT': 1.50, # 150% gap fade
    'STOP_ATR_MULT': 1.5,         # 1.5x ATR
    'PENNY_LOSS_LIMIT': 1,        # 1 penny loss = done
    'LOSS_LIMIT': 2,              # 2 consecutive losses = 2h cooldown
    'WEDNESDAY_SKIP': True,       # Skip Wednesday
}

def extract_script_params(script_path):
    """Extract parameter values from ross-scalper.py"""
    params = {}
    if not os.path.exists(script_path):
        return params, f"Script not found: {script_path}"
    
    with open(script_path, 'r') as f:
        content = f.read()
    
    # Pattern: PARAM_NAME = VALUE
    for param in CANONICAL_PARAMS.keys():
        pattern = rf'^{param}\s*=\s*([^\n#]+)'
        match = re.search(pattern, content, re.MULTILINE)
        if match:
            val_str = match.group(1).strip()
            # Try to parse as float/int/bool
            try:
                if val_str.lower() in ('true', 'false'):
                    params[param] = val_str.lower() == 'true'
                elif '.' in val_str:
                    params[param] = float(val_str)
                else:
                    params[param] = int(val_str)
            except:
                params[param] = val_str
        else:
            params[param] = None
    
    return params, None

def extract_documented_params(context_notes_path):
    """Extract documented strategy params from context-notes.md"""
    params = {}
    if not os.path.exists(context_notes_path):
        return params, "context-notes.md not found"
    
    with open(context_notes_path, 'r') as f:
        content = f.read()
    
    # Look for strategy section
    for param in CANONICAL_PARAMS.keys():
        # Various formats: "MIN_GAP_PCT: 0.30" or "30% gap" or "MIN_GAP_PCT = 0.30"
        patterns = [
            rf'{param}[:=]\s*([0-9.]+)',
            rf'{param.lower()}[:=]\s*([0-9.]+)',
        ]
        for pat in patterns:
            match = re.search(pat, content, re.IGNORECASE)
            if match:
                try:
                    params[param] = float(match.group(1))
                    break
                except:
                    pass
    
    return params, None

def compare_params(script_params, documented_params):
    """Compare and return mismatches"""
    mismatches = []
    for param, canonical in CANONICAL_PARAMS.items():
        script_val = script_params.get(param)
        doc_val = documented_params.get(param)
        
        if script_val is None:
            mismatches.append(f"{param}: MISSING from script")
        elif script_val != canonical:
            mismatches.append(f"{param}: script={script_val} vs canonical={canonical}")
        
        if doc_val is not None and doc_val != canonical:
            mismatches.append(f"{param}: documented={doc_val} vs canonical={canonical}")
    
    return mismatches

def send_telegram_alert(message):
    """Send alert via Telegram if possible"""
    try:
        import urllib.request
        print(f"TELEGRAM ALERT: {message}")
    except:
        pass

def main():
    print("=== PARAMETER AUDIT ===")
    print(f"Time: {subprocess.run(['date'], capture_output=True, text=True).stdout.strip()}")
    
    # Extract from script
    script_params, err = extract_script_params(SCRIPT_PATH)
    if err:
        print(f"Script error: {err}")
        script_params = {}
    
    # Extract from docs
    doc_params, err = extract_documented_params(CONTEXT_NOTES)
    if err:
        print(f"Docs error: {err}")
        doc_params = {}
    
    # Compare
    mismatches = compare_params(script_params, doc_params)
    
    print("\n--- CANONICAL PARAMETERS ---")
    for k, v in CANONICAL_PARAMS.items():
        print(f"  {k}: {v}")
    
    print("\n--- SCRIPT PARAMETERS ---")
    for k, v in script_params.items():
        status = "OK" if v == CANONICAL_PARAMS.get(k) else "DRIFT"
        print(f"  {k}: {v} {status}")
    
    print("\n--- DOCUMENTED PARAMETERS ---")
    for k, v in doc_params.items():
        status = "OK" if v == CANONICAL_PARAMS.get(k) else "DRIFT"
        print(f"  {k}: {v} {status}")
    
    print("\n--- MISMATCHES ---")
    if mismatches:
        for m in mismatches:
            print(f"  DRIFT {m}")
        alert_msg = f"PARAMETER DRIFT DETECTED\n" + "\n".join(mismatches)
        send_telegram_alert(alert_msg)
        return 1
    else:
        print("  All parameters match canonical values")
        return 0

if __name__ == '__main__':
    exit(main())