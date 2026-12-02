#!/usr/bin/env python3
"""
7-Factor Options Scoring for 0-14 DTE Cron Scans
Part of fractal-options-prediction skill.
"""

import json
from datetime import date
from math import log10
from typing import Dict, List

def parse_oc_symbol(sym: str) -> tuple:
    """Parse QQQ260612C00730000 -> ('QQQ', date(2026,6,12), 'C', 730.0)"""
    underlying = sym[:3]
    date_str = sym[3:9]
    year = 2000 + int(date_str[:2])
    month = int(date_str[2:4])
    day = int(date_str[4:6])
    exp = date(year, month, day)
    opt_type = sym[9]
    strike = int(sym[10:]) / 1000
    return underlying, exp, opt_type, strike

def score_setup(contract: Dict, underlying_price: float) -> Dict:
    """
    Score a single option contract using 7-factor model.
    
    Args:
        contract: Dict with keys: symbol, dte, type, strike, iv, delta, theta, 
                  volume, bid, ask, spread_pct
        underlying_price: Current price of underlying
    
    Returns:
        Contract dict with added scoring fields
    """
    mid = (contract['bid'] + contract['ask']) / 2
    otm_pct = ((contract['strike'] - underlying_price) / underlying_price * 100) \
        if contract['type'] == 'C' \
        else ((underlying_price - contract['strike']) / underlying_price * 100)
    
    delta = abs(contract['delta'])
    
    # Delta Quality (0-10)
    if 0.15 <= delta <= 0.40:
        delta_score = 10
    elif 0.40 < delta <= 0.55:
        delta_score = 7
    elif 0.10 <= delta < 0.15:
        delta_score = 5
    else:
        delta_score = 2
    
    # IV Reasonableness (0-10)
    iv = contract['iv']
    if 0.20 <= iv <= 0.35:
        iv_score = 10
    elif 0.15 <= iv < 0.20:
        iv_score = 7
    elif 0.35 < iv <= 0.45:
        iv_score = 5
    else:
        iv_score = 3
    
    # Volume (log scale, 0-10)
    vol = contract['volume']
    vol_score = min(10, max(1, log10(vol) * 2.5)) if vol > 0 else 1
    
    # Spread Tightness (0-10)
    spread = contract['spread_pct']
    if spread <= 2:
        spread_score = 10
    elif spread <= 5:
        spread_score = 7
    elif spread <= 10:
        spread_score = 4
    else:
        spread_score = 1
    
    # Theta Efficiency (0-10)
    theta_per_dollar = abs(contract['theta']) / mid if mid > 0 else 10
    if theta_per_dollar <= 0.05:
        theta_score = 10
    elif theta_per_dollar <= 0.10:
        theta_score = 7
    elif theta_per_dollar <= 0.15:
        theta_score = 4
    else:
        theta_score = 2
    
    # DTE Sweet Spot (0-10)
    dte = contract['dte']
    if 2 <= dte <= 5:
        dte_score = 10
    elif dte == 1 or dte == 6:
        dte_score = 6
    else:
        dte_score = 3
    
    # OTM Distance (0-10)
    if 0.5 <= otm_pct <= 3:
        otm_score = 10
    elif otm_pct < 0.5:
        otm_score = 5
    elif otm_pct <= 5:
        otm_score = 7
    else:
        otm_score = 3
    
    total = delta_score + iv_score + vol_score + spread_score + theta_score + dte_score + otm_score
    
    return {
        **contract,
        'mid': mid,
        'otm_pct': otm_pct,
        'theta_per_dollar': theta_per_dollar,
        'score': total,
        'delta_score': delta_score,
        'iv_score': iv_score,
        'vol_score': vol_score,
        'spread_score': spread_score,
        'theta_score': theta_score,
        'dte_score': dte_score,
        'otm_score': otm_score,
        'verdict': 'HIGH' if total >= 60 else ('ACTIONABLE' if total >= 55 else 'MONITOR')
    }

def score_candidates(candidates: List[Dict], underlying_prices: Dict[str, float]) -> List[Dict]:
    """Score and sort all candidates."""
    scored = []
    for c in candidates:
        ul = c['underlying']
        price = underlying_prices.get(ul, 0)
        if price > 0:
            scored.append(score_setup(c, price))
    scored.sort(key=lambda x: x['score'], reverse=True)
    return scored

def format_score_line(c: Dict) -> str:
    """Format a single scored candidate for output."""
    return (f"{c['symbol']} | Score: {c['score']:.0f} [{c['verdict']}] | "
            f"Δ{c['delta']:.3f} IV{c['iv']:.1%} Vol{c['vol']:,} "
            f"${c['mid']:.2f} Spread{c['spread_pct']:.1f}% "
            f"θ/{c['mid']:.2f}={c['theta_per_dollar']:.2f} "
            f"OTM{c['otm_pct']:.1f}% DTE{c['dte']}")

if __name__ == '__main__':
    # Demo with sample data
    sample = {
        'symbol': 'QQQ260612C00730000',
        'underlying': 'QQQ',
        'dte': 3,
        'type': 'C',
        'strike': 730,
        'iv': 0.2133,
        'delta': 0.293,
        'theta': -0.83,
        'volume': 19426,
        'bid': 2.50,
        'ask': 2.60,
        'spread_pct': 3.8,
    }
    result = score_setup(sample, 715.53)
    print(format_score_line(result))
    print(json.dumps(result, indent=2, default=str))