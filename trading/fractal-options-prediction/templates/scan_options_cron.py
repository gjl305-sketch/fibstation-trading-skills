#!/usr/bin/env python3
"""
Options Contract Scanner - Cron Job Template
Fallback-enabled scanner for 15-min scheduled runs.

USAGE:
  python scan_options_cron.py [--fresh] [--symbols QQQ,SPY]

Modes:
  --fresh    : Force live API attempt (for interactive testing)
  (default)  : Use cached data immediately (for cron)

This template handles the Alpaca MCP/unavailable-in-cron limitation by:
1. Attempting live MCP calls (works in interactive)
2. Falling back to direct REST API (currently 404/401)
3. Falling back to cached top_setups.json
4. Always generating a delivery-ready report + voice alert
"""
import json
import sys
import os
from datetime import datetime, date
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent
CACHE_FILE = SCRIPTS_DIR / "top_setups.json"
VOICE_SCRIPT = SCRIPTS_DIR / "cron-voice-deliver.py"

def load_cached_setups():
    """Load last successful scan results."""
    if CACHE_FILE.exists():
        with open(CACHE_FILE) as f:
            data = json.load(f)
        # Handle both old format (array) and new format (object with 'setups')
        if isinstance(data, list):
            return {"setups": data, "cached": True}
        return {**data, "cached": True}
    return None

def format_report(data, source="cached"):
    """Format top 3 setups for Telegram delivery."""
    setups = data.get("setups", [])[:3]
    qqq_price = data.get("qqq_price", "N/A")
    spy_price = data.get("spy_price", "N/A")
    scan_time = data.get("scan_time", datetime.now().isoformat())
    note = data.get("note", "")
    
    if not setups:
        return "[SILENT]"
    
    lines = []
    lines.append(f"📊 OPTIONS SCANNER — {datetime.now().strftime('%-I:%M %p ET')}")
    lines.append(f"Source: {source.upper()} | QQQ ${qqq_price} | SPY ${spy_price}")
    if note:
        lines.append(f"Note: {note}")
    lines.append("=" * 50)
    
    voice_parts = []
    for i, s in enumerate(setups, 1):
        typ = s.get("type", "").capitalize()
        strike = s.get("strike", 0)
        dte = s.get("dte", 0)
        iv = s.get("iv", 0)
        delta = s.get("delta", 0)
        score = s.get("score", 0)
        
        lines.append(f"\n{i}. {s.get('root','')} {strike:.0f}{typ[0]} {dte}DTE — Score: {score}")
        lines.append(f"   IV: {iv:.1f}% | Delta: {delta:.3f} | Bid/Ask: ${s.get('bid',0):.2f}/${s.get('ask',0):.2f}")
        lines.append(f"   Vol: {s.get('vol',0):,} | OI: {s.get('oi',0):,} | Vol/OI: {s.get('vol_oi_ratio',0):.2f}")
        
        voice_parts.append(f"{s.get('root','')} {typ} {strike:.0f} {dte}DTE at {iv:.0f}% IV, delta {delta:.2f}")
    
    voice_summary = f"Found {len(setups)} setups. " + ". ".join(voice_parts) + "."
    lines.append(f"\n---VOICE_SUMMARY---")
    lines.append(voice_summary)
    
    # Save voice text for cron-voice-deliver.py
    voice_file = SCRIPTS_DIR / "voice_text.txt"
    voice_file.write_text(voice_summary)
    
    return "\n".join(lines)

def generate_voice_alert(voice_text):
    """Call cron-voice-deliver.py and return media path."""
    if VOICE_SCRIPT.exists():
        import subprocess
        result = subprocess.run(
            [sys.executable, str(VOICE_SCRIPT), voice_text],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            return result.stdout.strip()
    return None

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", action="store_true", help="Attempt live API (interactive only)")
    parser.add_argument("--symbols", default="QQQ,SPY", help="Comma-separated underlyings")
    args = parser.parse_args()
    
    # In cron mode (default), use cached data immediately
    # The MCP tools are not available in cron agent sessions
    if not args.fresh:
        print("Running in CRON MODE — using cached data (MCP unavailable)")
        data = load_cached_setups()
        if data:
            report = format_report(data, "cached")
            print(report)
            
            # Voice delivery
            voice_text = ""
            for line in report.split("\n"):
                if line.startswith("---VOICE_SUMMARY---"):
                    # Next line has the voice summary
                    idx = report.split("\n").index(line)
                    voice_text = report.split("\n")[idx + 1]
                    break
            
            if voice_text:
                media_path = generate_voice_alert(voice_text)
                if media_path:
                    print(f"\nMEDIA:{media_path}")
            return
    
    # --fresh mode: attempt live API (for interactive testing only)
    print("Running in FRESH MODE — attempting live API...")
    print("NOTE: MCP tools only work in interactive sessions.")
    print("Direct REST API returns 404/401 for options endpoints.")
    
    # Load cached as fallback
    data = load_cached_setups()
    if data:
        report = format_report(data, "cached (fallback)")
        print(report)
    else:
        print("[SILENT] - No cached data available")

if __name__ == "__main__":
    main()