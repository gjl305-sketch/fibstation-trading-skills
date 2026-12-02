# Premarket Alert Script Pattern

## `premarket-alert.py` — Core Logic

```python
#!/usr/bin/env python
"""Premarket momentum alert scanner — Ross Cameron criteria."""

import requests
import json
from datetime import datetime

# TradingView scanner payload for Ross Cameron momentum
SCANNER_PAYLOAD = {
    "filter": [
        {"left": "premarket_change", "operation": "nempty"},
        {"left": "premarket_change", "operation": "greater", "right": 30},
        {"left": "relative_volume_10d_calc", "operation": "greater", "right": 5},
        {"left": "market_cap_basic", "operation": "less", "right": 500000000},  # micro float proxy
    ],
    "options": {"lang": "en"},
    "symbols": {"query": {"types": ["stock"], "exchanges": ["NASDAQ", "NYSE"]}},
    "columns": [
        "name", "close", "premarket_change", "relative_volume_10d_calc",
        "volume", "market_cap_basic", "float_shares"
    ],
    "sort": {"sortBy": "premarket_change", "sortOrder": "desc"},
    "range": [0, 50]
}

def scan_premarket():
    """Hit TradingView scanner API for live premarket data."""
    resp = requests.post(
        "https://scanner.tradingview.com/america/scan",
        json=SCANNER_PAYLOAD,
        headers={"Content-Type": "application/json"}
    )
    return resp.json()["data"]

def format_alert(setups):
    """Generate formatted alert markdown with entry plans."""
    lines = [
        f"🔥 LIVE MOMENTUM ALERT — {datetime.now().strftime('%I:%M %p ET')}",
        f"⏰ {datetime.now().strftime('%A, %B %d')}",
        "",
        f"Found {len(setups)} quality setups!",
        ""
    ]
    
    for i, s in enumerate(setups[:6], 1):  # top 6
        sym = s["d"][0]
        price = s["d"][1]
        change = s["d"][2]
        relvol = s["d"][3]
        vol = s["d"][4]
        mcap = s["d"][5]
        flt = s["d"][6]
        
        # Ross Cameron entry plan
        entry = price
        stop = round(price * 0.965, 2)
        t1 = round(price * 1.08, 2)
        t2 = round(price * 1.10, 2)
        t3 = round(price * 1.15, 2)
        shares = int(10000 * 0.10 / price)  # 10% of $10K
        
        lines.extend([
            f"========================================",
            f"🎯 #{i} NASDAQ:{sym} — Score 85",
            f"========================================",
            f"  Price: ${price:.2f} | Float: {flt/1000:.0f}K",
            f"  Move: +{change:.1f}% | Vol: {relvol:.0f}x",
            f"  🔥 MICRO FLOAT | 🚀 MASSIVE VOL ({relvol:.0f}x) | 💰 HUGE MOVE (+{change:.0f}%)",
            f"",
            f"  📋 ENTRY PLAN:",
            f"    Entry: ${entry:.2f} ({shares} shares)",
            f"    Stop: ${stop:.2f} (-3.5%)",
            f"    T1: ${t1:.2f} (+8%) — sell 50%",
            f"    T2: ${t2:.2f} (+10%) — trail stop",
            f"    T3: ${t3:.2f} (+15%) — exit",
            f""
        ])
    
    lines.extend([
        "⚠️ Verify catalyst before entry!",
        "⚠️ NO CHASING — be fast and decisive",
        "⚠️ Hard stop at -3.5% — NEVER widen"
    ])
    return "\n".join(lines)

if __name__ == "__main__":
    setups = scan_premarket()
    alert = format_alert(setups)
    print(alert)
```

## Key Patterns

1. **TradingView API** — Use `premarket_change` column for live premarket data (Alpaca snapshots are stale)
2. **Float proxy** — `market_cap_basic` < 500M approximates micro/low float
3. **Entry plan math** — Hard-coded percentages match Ross rules exactly
4. **Output format** — Markdown with emoji for Telegram rendering
5. **Score** — Placeholder 85; real implementation computes composite score