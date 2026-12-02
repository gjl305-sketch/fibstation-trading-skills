#!/usr/bin/env python3
"""Read pre-processed options scan cache directly - avoids processing individual chain files"""
import json, os
from datetime import date

TODAY = date(2026, 6, 23)
CACHE_DIR = os.path.expanduser("~/AppData/Local/hermes/cache/terminal/hermes-results")
CACHE_FILE = os.path.join(CACHE_DIR, "options_scan_latest.json")

def read_scan_cache(filepath):
    """Read pre-processed scan results from cache"""
    if not os.path.exists(filepath):
        return None
    with open(filepath, 'r') as f:
        return json.load(f)

data = read_scan_cache(CACHE_FILE)
if not data:
    print("[SILENT] - No cache file found")
    exit(0)

fractal = data.get('fractal_picks', [])
high_conv = data.get('high_conviction', [])
extreme_vol = data.get('extreme_vol_oi', [])

print(f"JULY 2026 OPTIONS SCAN - Using cache from {data.get('timestamp', 'unknown')}")
print(f"Total scanned: {data.get('total_scanned', 0)}")

if extreme_vol:
    print(f"\nEXTREME VOL/OI ({len(extreme_vol)}):")
    for c in extreme_vol[:5]:
        print(f"  {c['symbol']} | {c['ul']} {c['type'][0].upper()} {c['strike']:.0f} | DTE:{c['dte']} | Score:{c['score']} | Vol/OI:{c['vol_oi']}x")

if fractal:
    print(f"\nFRACTAL SETUPS ({len(fractal)}):")
    for c in fractal[:5]:
        print(f"  {c['symbol']} | {c['ul']} {c['type'][0].upper()} {c['strike']:.0f} | DTE:{c['dte']} | Score:{c['score']} | IV:{c['iv']:.1%}")

if high_conv:
    print(f"\nHIGH CONVICTION ({len(high_conv)}):")
    for c in high_conv[:5]:
        print(f"  {c['symbol']} | {c['ul']} {c['type'][0].upper()} {c['strike']:.0f} | Score:{c['score']} | Vol:{c['vol']}")

# Output for Telegram/voice delivery
if fractal or high_conv:
    top = high_conv[0] if high_conv else fractal[0]
    print(f"\nTOP PICK: {top['symbol']} {top['ul']} {top['strike']:.0f}{top['type'][0].upper()} Score:{top['score']} IV:{top['iv']:.1%}")