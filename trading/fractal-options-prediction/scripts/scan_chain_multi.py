#!/usr/bin/env python3
"""
scan_chain_multi.py — Multi-chain options scanner for cron jobs.

Reads Alpaca option chain output files (near-DTE + long-DTE), scores all
candidates using the 7-factor model, detects extreme vol/OI activity, and
checks cross-ETF divergence.

Usage:
  1. Fetch chains via MCP:
     mcp_alpaca_get_option_chain(underlying_symbol="QQQ", ...)
     mcp_alpaca_get_option_chain(underlying_symbol="SPY", ...)
  
  2. Save results to files (MCP caches them automatically)
  
  3. Run this scanner on the cached files:
     python3 scan_chain_multi.py
  
  4. Alternatively, pass file paths as arguments:
     python3 scan_chain_multi.py --qqq file1.txt --qqq-long file2.txt \
       --spy file3.txt --spy-long file4.txt \
       --qqq-price 721.31 --spy-price 741.67

Dependencies: None beyond Python stdlib (json, math, datetime).
"""

import json, math, sys, argparse
from datetime import date, datetime
from pathlib import Path

# Default cache paths (Hermes desktop app conventions)
DEFAULT_CACHE = Path(r"C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results")


def parse_oc_symbol(sym):
    """Parse 18-char OCC symbol: QQQ260616P00696000 -> (QQQ, 2026-06-16, put, 696.0)"""
    c = sym.split('_')[0]
    if len(c) < 18:
        return None, None, None, None
    ul = c[:3]
    try:
        exp = datetime.strptime(c[3:9], '%y%m%d').date()
    except ValueError:
        return None, None, None, None
    typ = 'call' if c[9] == 'C' else 'put'
    strike = int(c[10:]) / 1000.0
    return ul, exp, typ, strike


def load_chain(filepath):
    """Load a chain file (double-encoded JSON from mcp_alpaca_get_option_chain)."""
    content = open(str(filepath), 'r', encoding='utf-8').read()
    outer = json.loads(content)
    inner = json.loads(outer['result'])
    snapshots = inner.get('snapshots', {})
    next_page = inner.get('next_page_token')
    return snapshots, next_page


def score_candidate(data, underlying_price, today):
    """7-factor scoring model. Handles missing Greeks/IV gracefully."""
    greeks = data.get('greeks', {}) or {}
    iv = data.get('impliedVolatility')
    if iv is None:
        iv = 0
    delta = greeks.get('delta', 0) or 0
    theta = greeks.get('theta', 0) or 0

    quote = data.get('latestQuote', {})
    bp = quote.get('bp')
    ap = quote.get('ap')
    if bp is None or ap is None or bp == 0 or ap == 0:
        spread_pct = 999
    else:
        spread_pct = (ap - bp) / bp * 100

    sym = data.get('symbol', '')
    ul, exp, typ, strike = parse_oc_symbol(sym)
    if exp is None:
        return 0, {}
    dte = (exp - today).days
    if dte < 0:
        return 0, {}

    mid = (ap + bp) / 2 if (ap and bp) else 0
    if typ == 'call':
        otm_pct = max(0, (strike - underlying_price) / underlying_price * 100)
    else:
        otm_pct = max(0, (underlying_price - strike) / underlying_price * 100)

    daily_bar = data.get('dailyBar', {}) or {}
    vol = daily_bar.get('v', 0) or 0
    prev_bar = data.get('prevDailyBar', {}) or {}
    prev_vol = prev_bar.get('v', 0) or 0
    vol_ratio = vol / prev_vol if prev_vol > 0 else (vol if vol > 0 else 0)

    abs_delta = abs(delta)
    iv_pct = iv * 100

    # 1. Delta Quality (0-10)
    if abs_delta == 0:
        dq = 0  # missing Greeks
    elif 0.15 <= abs_delta <= 0.40:
        dq = 10
    elif 0.40 < abs_delta <= 0.55:
        dq = 7
    elif 0.10 <= abs_delta < 0.15:
        dq = 5
    else:
        dq = 2

    # 2. IV Reasonableness (0-10)
    if iv_pct == 0:
        ir = 0
    elif 20 <= iv_pct <= 35:
        ir = 10
    elif 15 <= iv_pct < 20:
        ir = 7
    elif 35 < iv_pct <= 45:
        ir = 5
    elif 45 < iv_pct <= 80:
        ir = 3
    elif iv_pct > 80:
        ir = 2
    else:
        ir = 3

    # 3. Volume (log scale) (0-10)
    vs = min(10, math.log10(max(1, vol)) * 2.5)

    # 4. Spread Tightness (0-10)
    if spread_pct <= 2:
        st = 10
    elif spread_pct <= 5:
        st = 7
    elif spread_pct <= 10:
        st = 4
    elif spread_pct == 999 or spread_pct > 50:
        st = 0
    else:
        st = 1

    # 5. Theta Efficiency (0-10)
    if mid > 0 and abs_delta > 0:
        theta_ratio = abs(theta) / mid
        if theta_ratio <= 0.05:
            te = 10
        elif theta_ratio <= 0.10:
            te = 7
        elif theta_ratio <= 0.15:
            te = 4
        elif theta_ratio <= 0.25:
            te = 2
        else:
            te = 1
    elif abs_delta == 0:
        te = 0
    else:
        te = 2

    # 6. DTE Sweet Spot (0-10) — dual strategy
    if 30 <= dte <= 45:
        ds = 10
    elif 2 <= dte <= 5:
        ds = 10
    elif dte in (1, 6):
        ds = 8
    elif 7 <= dte <= 14:
        ds = 7
    elif 15 <= dte <= 21:
        ds = 6
    elif 22 <= dte <= 30:
        ds = 7
    elif 45 < dte <= 60:
        ds = 6
    elif dte == 0:
        ds = 4
    else:
        ds = 3

    # 7. OTM Distance (0-10)
    if 0.5 <= otm_pct <= 3:
        od = 10
    elif otm_pct < 0.5:
        od = 5
    elif 3 < otm_pct <= 5:
        od = 7
    elif otm_pct > 10:
        od = 1
    else:
        od = 3

    total = dq + ir + vs + st + te + ds + od
    return total, {
        'symbol': sym, 'ul': ul, 'exp': str(exp), 'typ': typ,
        'strike': round(strike, 1), 'dte': dte, 'delta': round(abs_delta, 4),
        'iv': round(iv_pct, 1), 'vol': vol, 'prev_vol': prev_vol,
        'vol_ratio': round(vol_ratio, 1), 'spread_pct': round(spread_pct, 1),
        'otm_pct': round(otm_pct, 2), 'theta': round(theta, 4),
        'mid': round(mid, 2), 'score': total,
    }


def find_extreme_vol(snapshots, today, threshold=5, min_vol=200):
    """Find contracts with extreme vol/OI ratios (>threshold)."""
    notable = []
    for sym, data in snapshots.items():
        daily = data.get('dailyBar', {}) or {}
        prev = data.get('prevDailyBar', {}) or {}
        vol = daily.get('v', 0) or 0
        pv = prev.get('v', 0) or 0
        ratio = vol / pv if pv > 0 else 0
        ul, exp, typ, strike = parse_oc_symbol(sym)
        if exp is None:
            continue
        dte = (exp - today).days
        if dte < 0:
            continue
        if ratio > threshold and vol > min_vol:
            greeks = data.get('greeks', {}) or {}
            delta = greeks.get('delta', 0)
            iv = data.get('impliedVolatility', 0)
            iv_pct = iv * 100 if iv else 0
            quote = data.get('latestQuote', {})
            bp = quote.get('bp', 0)
            ap = quote.get('ap', 0)
            spread = ((ap - bp) / bp * 100) if bp and ap and bp > 0 else 0
            notable.append({
                'sym': sym, 'ul': ul, 'typ': typ, 'strike': strike,
                'dte': dte, 'vol': vol, 'vol_ratio': round(ratio, 1),
                'iv': round(iv_pct, 1), 'delta': round(abs(delta), 4),
                'spread': round(spread, 1),
            })
    notable.sort(key=lambda x: x['vol_ratio'], reverse=True)
    return notable


def check_divergence(qqq_data, spy_data, qqq_price, spy_price, label=""):
    """Check QQQ vs SPY for rotational divergence."""
    print(f"  QQQ {label}: ${qqq_price} | SPY {label}: ${spy_price}")
    qqq_puts = sum(1 for d in qqq_data if d.get('typ') == 'put' and d.get('score', 0) >= 40)
    qqq_calls = sum(1 for d in qqq_data if d.get('typ') == 'call' and d.get('score', 0) >= 40)
    spy_puts = sum(1 for d in spy_data if d.get('typ') == 'put' and d.get('score', 0) >= 40)
    spy_calls = sum(1 for d in spy_data if d.get('typ') == 'call' and d.get('score', 0) >= 40)

    if qqq_puts > qqq_calls and spy_puts > spy_calls:
        return "Consensus bearish — puts dominate both, trade either"
    elif qqq_calls > qqq_puts and spy_calls > spy_puts:
        return "Consensus bullish — calls dominate both, trade either"
    elif qqq_calls > qqq_puts and spy_puts > spy_calls:
        return "Bullish rotation — QQQ calls, SPY puts (risk-on tech)"
    elif qqq_puts > qqq_calls and spy_calls > spy_puts:
        return "Bearish rotation — QQQ puts, SPY calls (risk-off tech)"
    else:
        return "Mixed — no clear divergence signal"


def scan_files(chain_files, today, **prices):
    """
    chain_files: list of (filepath, price, name, label)
    Returns dict of findings.
    """
    findings = {'setups': [], 'extreme_vol': {}, 'divergence': None}

    for filepath, ul_price, ul_name, label in chain_files:
        if not filepath.exists():
            print(f"  [SKIP] {ul_name} {label}: file not found at {filepath}")
            continue

        snapshots, next_page = load_chain(str(filepath))
        for sym, data in snapshots.items():
            data['symbol'] = sym

        # Score candidates
        candidates = []
        for sym, data in snapshots.items():
            score, details = score_candidate(data, ul_price, today)
            if score >= 25:
                candidates.append((score, details))
        candidates.sort(key=lambda x: x[0], reverse=True)

        # Find extreme vol
        extreme = find_extreme_vol(snapshots, today)
        findings['extreme_vol'][f"{ul_name}_{label}"] = extreme
        findings['setups'].extend(candidates[:10])

    # Check divergence across all
    all = findings['setups']
    qqq = [d for s, d in all if d.get('ul') == 'QQQ']
    spy = [d for s, d in all if d.get('ul') == 'SPY']
    if qqq and spy:
        findings['divergence'] = check_divergence(
            qqq, spy, prices.get('qqq', 0), prices.get('spy', 0))

    findings['setups'].sort(key=lambda x: x[0], reverse=True)
    return findings


def main():
    parser = argparse.ArgumentParser(description="Multi-chain options scanner")
    parser.add_argument('--qqq', help="QQQ near-DTE chain file path")
    parser.add_argument('--qqq-long', help="QQQ long-DTE chain file path")
    parser.add_argument('--spy', help="SPY near-DTE chain file path")
    parser.add_argument('--spy-long', help="SPY long-DTE chain file path")
    parser.add_argument('--qqq-price', type=float, default=721.31)
    parser.add_argument('--spy-price', type=float, default=741.67)
    parser.add_argument('--date', help="Scan date YYYY-MM-DD, default=today")
    args = parser.parse_args()

    today = datetime.strptime(args.date, '%Y-%m-%d').date() if args.date else date.today()

    # Build chain file list
    cache = DEFAULT_CACHE
    qqq_file = Path(args.qqq) if args.qqq else None
    qqq_long_file = Path(args.qqq_long) if args.qqq_long else None
    spy_file = Path(args.spy) if args.spy else None
    spy_long_file = Path(args.spy_long) if args.spy_long else None

    chain_files = []
    if qqq_file and qqq_file.exists():
        chain_files.append((qqq_file, args.qqq_price, "QQQ", "near-DTE"))
    if qqq_long_file and qqq_long_file.exists():
        chain_files.append((qqq_long_file, args.qqq_price, "QQQ", "long-DTE"))
    if spy_file and spy_file.exists():
        chain_files.append((spy_file, args.spy_price, "SPY", "near-DTE"))
    if spy_long_file and spy_long_file.exists():
        chain_files.append((spy_long_file, args.spy_price, "SPY", "long-DTE"))

    if not chain_files:
        print("No chain files found. Pass paths via --qqq, --spy, etc.")
        sys.exit(1)

    findings = scan_files(chain_files, today, qqq=args.qqq_price, spy=args.spy_price)

    # Report
    print(f"=== Options Scanner — {today} ===")
    print(f"QQQ: ${args.qqq_price} | SPY: ${args.spy_price}")
    print()

    for score, d in findings['setups'][:8]:
        print(f"  {d['ul']} {d['strike']}{d['typ'][0].upper()} "
              f"{d['dte']}DTE Δ={d['delta']} IV={d['iv']}% "
              f"vol={d['vol']} ratio={d['vol_ratio']}x spread={d['spread_pct']}% "
              f"θ={d['theta']} prem=${d['mid']} — Score: {score}")

    print(f"\nDivergence: {findings['divergence']}")

    if any(v for v in findings['extreme_vol'].values()):
        print("\nExtreme vol/OI (>5x):")
        for key, items in findings['extreme_vol'].items():
            if items:
                for n in items[:5]:
                    print(f"  {n['sym']}: {n['vol_ratio']}x vol/OI" + 
                          (f" Δ={n['delta']} IV={n['iv']}%" if n['iv'] else ""))

    print(f"\nTotal top-10+ setups: {len(findings['setups'])}")


if __name__ == '__main__':
    main()