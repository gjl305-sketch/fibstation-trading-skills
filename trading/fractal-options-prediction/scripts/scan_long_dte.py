#!/usr/bin/env python3
"""
Long-DTE fractal scanner (15-45 DTE) — reusable scoring script for QQQ/SPY.
Scores option chain cache files against the 7-factor model, filtering for
the 15-45 DTE range (the fractal sweet spot).
"""
import json, sys, os, math
from datetime import datetime, date
from pathlib import Path

CACHE = Path(os.environ.get('HERMES_CACHE_DIR',
    r"C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results"))

def parse_oc_symbol(sym):
    """Parse 18-char OCC symbol: QQQ260610P00724000 -> (QQQ, date, call/put, strike)"""
    c = sym.split('_')[0]
    if len(c) < 18: return None, None, None, None
    ul = c[:3]
    try: exp = datetime.strptime(c[3:9], '%y%m%d').date()
    except: return None, None, None, None
    typ = 'call' if c[9] == 'C' else 'put'
    strike = int(c[10:]) / 1000.0
    return ul, exp, typ, strike

def score_setup(sym, data, underlying_price, today):
    """7-factor scoring model. Returns dict or None."""
    ul, exp, typ, strike = parse_oc_symbol(sym)
    if ul is None: return None
    dte = (exp - today).days
    if dte < 0 or dte > 60: return None

    greeks = data.get('greeks') or {}
    iv = data.get('impliedVolatility')
    delta = greeks.get('delta', 0)
    theta = greeks.get('theta', 0)
    lq = data.get('latestQuote') or {}
    ap = lq.get('ap', 0); bp = lq.get('bp', 0)
    db = data.get('dailyBar') or {}
    vol = db.get('v', 0) or 0
    pdb = data.get('prevDailyBar') or {}
    prev_vol = pdb.get('v', 0) or 1
    vol_oi_ratio = vol / max(prev_vol, 1) if prev_vol > 0 else vol

    if typ == 'put':
        otm_dist = ((underlying_price - strike) / underlying_price * 100) if strike <= underlying_price else -((strike - underlying_price) / underlying_price) * 100
    else:
        otm_dist = ((strike - underlying_price) / underlying_price * 100) if strike >= underlying_price else -((underlying_price - strike) / underlying_price) * 100

    if abs(otm_dist) > 8: return None
    if ap > 0 and bp > 0: spread_pct = (ap - bp) / ((ap + bp) / 2) * 100
    else: spread_pct = 99
    premium = (ap + bp) / 2 if ap > 0 and bp > 0 else ap if ap > 0 else bp
    abs_delta = abs(delta)

    # 1. Delta Quality (0-10)
    dq_score = 10 if 0.15 <= abs_delta <= 0.40 else 7 if 0.40 < abs_delta <= 0.55 else 5 if 0.10 <= abs_delta < 0.15 else 2
    # 2. IV Reasonableness (0-10)
    iv_score = 2
    if iv:
        if 0.20 <= iv <= 0.35: iv_score = 10
        elif 0.15 <= iv < 0.20: iv_score = 7
        elif 0.35 < iv <= 0.45: iv_score = 5
        elif 0.45 < iv <= 0.80: iv_score = 3
    # 3. Volume log scale (0-10)
    vol_score = min(10, math.log10(max(vol, 1)) * 2.5) if vol > 0 else 0
    # 4. Spread tightness (0-10)
    sp_score = 10 if spread_pct <= 2 else 7 if spread_pct <= 5 else 4 if spread_pct <= 10 else 1
    # 5. Theta efficiency (0-10)
    th_score = 2
    if premium > 0 and theta != 0:
        theta_eff = abs(theta) / premium
        th_score = 10 if theta_eff <= 0.05 else 7 if theta_eff <= 0.10 else 4 if theta_eff <= 0.15 else 2
    # 6. DTE sweet spot (0-10)
    if 30 <= dte <= 45: dte_score = 10
    elif 4 <= dte <= 7: dte_score = 10
    elif dte in (3, 8): dte_score = 8
    elif 9 <= dte <= 14: dte_score = 7
    elif 15 <= dte <= 21: dte_score = 6
    elif 22 <= dte <= 29: dte_score = 7
    elif 45 < dte <= 60: dte_score = 6
    elif dte in (1, 2): dte_score = 8
    elif dte == 0: dte_score = 3
    else: dte_score = 3
    # 7. OTM distance (0-10)
    abs_otm = abs(otm_dist)
    otm_score = 10 if 0.5 <= abs_otm <= 3.0 else 5 if abs_otm < 0.5 else 7 if 3.0 < abs_otm <= 5.0 else 3

    total = dq_score + iv_score + vol_score + sp_score + th_score + dte_score + otm_score
    return {'symbol': sym, 'ul': ul, 'typ': typ, 'exp': exp.isoformat(), 'strike': strike, 'dte': dte,
            'delta': round(abs_delta, 4), 'iv': round(iv, 4) if iv else None, 'vol': vol,
            'premium': round(premium, 2), 'spread_pct': round(spread_pct, 2),
            'otm_dist': round(otm_dist, 2), 'vol_oi_ratio': round(vol_oi_ratio, 1), 'score': total}

def load_chain_file(fname):
    """Load a cached MCP chain file. Handles double-encoded JSON and read_file prefixes."""
    fpath = CACHE / fname
    if not fpath.exists():
        print(f"WARNING: {fname} not found in {CACHE}", file=sys.stderr)
        return {}
    raw = fpath.read_text(encoding='utf-8')
    if raw[0] != '{':
        idx = raw.find('{')
        if idx < 0: return {}
        raw = raw[idx:]
    try: outer = json.loads(raw)
    except: return {}
    result_raw = outer.get('result')
    if not result_raw: return {}
    try: inner = json.loads(result_raw)
    except: inner = result_raw
    return inner.get('snapshots', {})

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Score long-DTE option chains')
    parser.add_argument('--qqq-file', help='QQQ chain cache filename')
    parser.add_argument('--spy-file', help='SPY chain cache filename')
    parser.add_argument('--qqq-price', type=float, default=0, help='QQQ underlying price')
    parser.add_argument('--spy-price', type=float, default=0, help='SPY underlying price')
    parser.add_argument('--min-dte', type=int, default=15, help='Minimum DTE (default: 15)')
    parser.add_argument('--max-dte', type=int, default=45, help='Maximum DTE (default: 45)')
    parser.add_argument('--today', help='Date string YYYY-MM-DD (default: today)')
    args = parser.parse_args()

    today = datetime.strptime(args.today, '%Y-%m-%d').date() if args.today else date.today()
    qqq_price = args.qqq_price
    spy_price = args.spy_price

    qqq_snaps = load_chain_file(args.qqq_file) if args.qqq_file else {}
    spy_snaps = load_chain_file(args.spy_file) if args.spy_file else {}

    all_cands = {'QQQ': [], 'SPY': []}
    for sym, data in qqq_snaps.items():
        r = score_setup(sym, data, qqq_price, today)
        if r and args.min_dte <= r['dte'] <= args.max_dte:
            all_cands['QQQ'].append(r)
    for sym, data in spy_snaps.items():
        r = score_setup(sym, data, spy_price, today)
        if r and args.min_dte <= r['dte'] <= args.max_dte:
            all_cands['SPY'].append(r)

    for ul in ['QQQ', 'SPY']:
        cands = sorted(all_cands[ul], key=lambda x: x['score'], reverse=True)
        print(f"\n{'='*80}")
        print(f"  {ul} {args.min_dte}-{args.max_dte} DTE — {len(cands)} qualifying")
        print(f"{'='*80}")
        print(f"  {'Symbol':<24} {'Strike':>8} {'DTE':>4} {'Δ':>7} {'IV':>7} {'Vol':>6} {'Sprd':>5} {'OTM%':>6} {'V/OI':>6} {'Score':>5}")
        print("  " + "-"*90)
        for c in cands[:10]:
            iv_str = f"{c['iv']*100:.0f}%" if c['iv'] else "N/A"
            print(f"  {c['symbol']:<24} {c['strike']:>8.2f} {c['dte']:>4d} {c['delta']:>7.4f} {iv_str:>7} {c['vol']:>6} {c['spread_pct']:>5.1f}% {c['otm_dist']:>6.2f}% {c['vol_oi_ratio']:>6.1f}x {c['score']:>5.0f}")
        if not cands:
            print("  (no qualifying contracts)")