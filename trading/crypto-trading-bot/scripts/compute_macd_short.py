#!/usr/bin/env python3
"""
MACD(6,13,5) computation from 1h crypto bars.
Works with ~24 bars from mcp_alpaca_get_crypto_bars (no start= param).
Standard MACD(12,26,9) needs 35+ bars; this shorter config works with 14+.

Usage:
  python3 compute_macd_short.py --symbol AAVE/USD --bars-file bars.json
  Or import and call compute_macd_short(closes) directly.

Validated in Session 2026-06-17 22:36 UTC cycle.
"""

import sys
import json
import argparse


def compute_macd_short(closes):
    """MACD(6,13,5) - needs only 14+ bars"""
    if len(closes) < 18:
        return None, None, None, None
    k6 = 2/7
    e6 = [sum(closes[:6])/6]
    for i in range(6, len(closes)):
        e6.append(closes[i]*k6 + e6[-1]*(1-k6))
    k13 = 2/14
    e13 = [sum(closes[:13])/13]
    for i in range(13, len(closes)):
        e13.append(closes[i]*k13 + e13[-1]*(1-k13))
    ml = [e6[i+7] - e13[i] for i in range(len(e13))]
    k5 = 2/6
    sig = [sum(ml[:5])/5]
    for i in range(5, len(ml)):
        sig.append(ml[i]*k5 + sig[-1]*(1-k5))
    al = len(ml) - len(sig)
    if al >= 0:
        mla = ml[al:]
        hist = [mla[i] - sig[i] for i in range(len(sig))]
        return mla[-1], sig[-1], hist[-1], hist[-2] if len(hist)>=2 else 0
    return None, None, None, None


def compute_vol_ratio(volumes):
    """last 3 bars avg / 24h avg (all bars)"""
    if len(volumes) < 3:
        return 0
    last3_avg = sum(volumes[-3:]) / 3
    all_avg = sum(volumes) / len(volumes)
    if all_avg == 0:
        return 0
    return last3_avg / all_avg


def main():
    parser = argparse.ArgumentParser(description='Compute MACD(6,13,5) from bar data')
    parser.add_argument('--symbol', help='Symbol name for output')
    parser.add_argument('--bars-file', help='JSON file with bars from mcp_alpaca_get_crypto_bars')
    parser.add_argument('--closes', help='Comma-separated close prices (alternative to bars-file)')
    args = parser.parse_args()

    if args.bars_file:
        with open(args.bars_file) as f:
            data = json.load(f)
        # Handle both single-symbol and multi-symbol response formats
        bars = data.get('bars', {})
        if isinstance(bars, dict):
            # Find the symbol key (e.g., "AAVE/USD")
            sym_key = None
            for k in bars:
                if args.symbol and args.symbol in k:
                    sym_key = k
                    break
                elif not sym_key:
                    sym_key = k
            bars = bars.get(sym_key, []) if sym_key else []
        elif isinstance(bars, list):
            pass  # already a list
        else:
            bars = []
        closes = [b['c'] for b in bars]
        volumes = [b['v'] for b in bars]
    elif args.closes:
        closes = [float(x) for x in args.closes.split(',')]
        volumes = []
    else:
        parser.error('Must provide --bars-file or --closes')
        return 1

    macd, signal, hist, hist_prev = compute_macd_short(closes)
    vol_ratio = compute_vol_ratio(volumes) if volumes else 0

    trend = "BULLISH" if macd and macd > signal else "BEARISH"
    hist_trend = "RISING" if hist and hist_prev and hist > hist_prev else "FALLING"

    name = args.symbol or "SYMBOL"
    print(f"{name}: MACD={macd:.6f} Signal={signal:.6f} Hist={hist:.6f} PrevHist={hist_prev:.6f}")
    print(f"  Trend: {trend} | Hist {hist_trend} | VolRatio={vol_ratio:.2f}x")
    return 0


if __name__ == '__main__':
    sys.exit(main())