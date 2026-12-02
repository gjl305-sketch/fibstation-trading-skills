#!/usr/bin/env python3
"""
Score inline options chain data using the 7-factor model.
Use this when MCP chain data is available but the automated scanners
don't cover the target expiry (e.g., monthly fractal setups).

Usage: Modify the *_PUTS and *_CALLS dicts with contract data from MCP,
then run: python3 score_inline_chains.py
"""
import math
from datetime import date

TODAY = date(2026, 6, 19)  # UPDATE: set to current scan date
QQQ_PRICE = 740.48  # UPDATE: set from mcp_alpaca_get_stock_snapshot
SPY_PRICE = 748.46  # UPDATE: set from mcp_alpaca_get_stock_snapshot
DTE = 28  # UPDATE: set from (expiry_date - TODAY).days

# Populate from mcp_alpaca_get_option_chain output
# Format: symbol -> {delta, iv (raw 0.xx), theta, gamma, vega, vol, bp, ap, strike}
QQQ_PUTS = {}
QQQ_CALLS = {}
SPY_PUTS = {}
SPY_CALLS = {}


def score(data, ul_price, sym, dte):
    delta = data["delta"]
    abs_delta = abs(delta)
    iv = data["iv"] * 100
    theta = data["theta"]
    vol = data["vol"]
    bp = data["bp"]
    ap = data["ap"]
    strike = data["strike"]
    typ = "put" if delta < 0 else "call"

    spread_pct = ((ap - bp) / bp * 100) if bp > 0 else 999
    mid = (bp + ap) / 2

    if typ == "call":
        otm_pct = ((strike - ul_price) / ul_price * 100) if strike > ul_price else 0
    else:
        otm_pct = ((ul_price - strike) / ul_price * 100) if strike < ul_price else 0

    s = 0

    # 1. Delta Quality (0-10)
    if 0.15 <= abs_delta <= 0.40:
        s += 10
    elif 0.40 < abs_delta <= 0.55:
        s += 7
    elif 0.10 <= abs_delta < 0.15:
        s += 5
    else:
        s += 2

    # 2. IV Reasonableness (0-10)
    if 20 <= iv <= 35:
        s += 10
    elif 15 <= iv < 20:
        s += 7
    elif 35 < iv <= 45:
        s += 5
    elif 45 < iv <= 80:
        s += 3
    else:
        s += 2

    # 3. Volume (log scale) (0-10)
    if vol > 0:
        s += min(10, math.log10(vol) * 2.5)

    # 4. Spread Tightness (0-10)
    if spread_pct <= 2:
        s += 10
    elif spread_pct <= 5:
        s += 7
    elif spread_pct <= 10:
        s += 4
    else:
        s += 1

    # 5. Theta Efficiency (0-10)
    if mid > 0 and theta != 0:
        theta_ratio = abs(theta) / mid
        if theta_ratio <= 0.05:
            s += 10
        elif theta_ratio <= 0.10:
            s += 7
        elif theta_ratio <= 0.15:
            s += 4
        else:
            s += 2

    # 6. DTE Sweet Spot (0-10)
    if 30 <= dte <= 45:
        s += 10
    elif 2 <= dte <= 5:
        s += 10
    elif dte == 1 or dte == 6:
        s += 8
    elif 7 <= dte <= 14:
        s += 7
    elif 15 <= dte <= 21:
        s += 6
    elif 22 <= dte <= 29:
        s += 7
    elif 45 < dte <= 60:
        s += 6
    else:
        s += 3

    # 7. OTM Distance (0-10)
    if 0.5 <= otm_pct <= 3:
        s += 10
    elif otm_pct < 0.5:
        s += 5
    elif 3 < otm_pct <= 5:
        s += 7
    else:
        s += 3

    return {
        "sym": sym,
        "typ": typ,
        "strike": strike,
        "dte": dte,
        "delta": round(abs_delta, 3),
        "iv": round(iv, 1),
        "theta": round(theta, 3),
        "gamma": round(data["gamma"], 4),
        "vega": round(data["vega"], 3),
        "vol": vol,
        "bp": bp,
        "ap": ap,
        "mid": round(mid, 2),
        "spread": round(spread_pct, 1),
        "otm": round(otm_pct, 2),
        "score": round(s, 1),
        "dir": "bearish" if typ == "put" else "bullish",
    }


all_results = []
for sym, data in QQQ_PUTS.items():
    all_results.append(score(data, QQQ_PRICE, sym, DTE))
for sym, data in QQQ_CALLS.items():
    all_results.append(score(data, QQQ_PRICE, sym, DTE))
for sym, data in SPY_PUTS.items():
    all_results.append(score(data, SPY_PRICE, sym, DTE))
for sym, data in SPY_CALLS.items():
    all_results.append(score(data, SPY_PRICE, sym, DTE))

all_results.sort(key=lambda x: x["score"], reverse=True)

print(f"=== INLINE CHAIN SCAN — {TODAY} ===")
print(f"QQQ: ${QQQ_PRICE:.2f} | SPY: ${SPY_PRICE:.2f} | DTE: {DTE}")
print()

for r in all_results:
    arrow = "📉" if r["dir"] == "bearish" else "📈"
    print(
        f"  {arrow} {r['sym']} | {r['typ'].upper()} {r['strike']:.0f} | "
        f"DTE {r['dte']} | Δ{r['delta']:.3f} | IV {r['iv']:.1f}% | "
        f"θ{r['theta']:.3f} | v{r['vega']:.3f} | Vol {r['vol']:,} | "
        f"Mid ${r['mid']:.2f} | Spread {r['spread']:.1f}% | "
        f"OTM {r['otm']:.1f}% | Score {r['score']}"
    )

print()
top = all_results[:3]
print("=== TOP PICKS ===")
for r in top:
    print(
        f"  {'📉' if r['dir'] == 'bearish' else '📈'} {r['sym']} — "
        f"Score {r['score']}/70"
    )
    print(
        f"    {r['typ'].upper()} {r['strike']:.0f} | DTE {r['dte']} | "
        f"Δ{r['delta']:.3f} | IV {r['iv']:.1f}% | θ{r['theta']:.3f} | "
        f"v{r['vega']:.3f} | Vol {r['vol']:,} | Mid ${r['mid']:.2f}"
    )
