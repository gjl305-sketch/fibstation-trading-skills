#!/usr/bin/env python3
"""
MACD(6,13,5) computation for ~24 bars (MCP fallback).
Usage: python3 macd_short_compute.py --data '{"BTC/USD": [...], "ETH/USD": [...]}'

Computes MACD with shorter periods (6,13,5) that work with only 14+ bars,
suitable for the ~24 bars returned by mcp_alpaca_get_crypto_bars without start=.
"""

import json
import sys
import argparse


def macd_short(closes):
    """Compute MACD(6,13,5) from close prices. Returns (macd, signal, hist, hist_prev)."""
    if len(closes) < 14:
        return None, None, None, None
    
    # EMA(6)
    k6 = 2/7
    e6 = [sum(closes[:6])/6]
    for i in range(6, len(closes)):
        e6.append(closes[i]*k6 + e6[-1]*(1-k6))
    
    # EMA(13)
    k13 = 2/14
    e13 = [sum(closes[:13])/13]
    for i in range(13, len(closes)):
        e13.append(closes[i]*k13 + e13[-1]*(1-k13))
    
    # MACD line
    ml = [e6[i+7] - e13[i] for i in range(len(e13))]
    
    # Signal EMA(5)
    k5 = 2/6
    sig = [sum(ml[:5])/5]
    for i in range(5, len(ml)):
        sig.append(ml[i]*k5 + sig[-1]*(1-k5))
    
    # Align
    al = len(ml) - len(sig)
    if al >= 0:
        mla = ml[al:]
        hist = [mla[i] - sig[i] for i in range(len(sig))]
        return mla[-1], sig[-1], hist[-1], hist[-2] if len(hist)>=2 else 0
    
    return None, None, None, None


def vol_ratio(volumes):
    """Compute current hour volume / 24h average hourly volume."""
    avg_24h = sum(volumes) / len(volumes)
    current_vol = volumes[-1] if volumes[-1] > 0 else volumes[-2]
    return current_vol / avg_24h if avg_24h > 0 else 0


def main():
    parser = argparse.ArgumentParser(description='Compute MACD(6,13,5) from bar data')
    parser.add_argument('--data', type=str, help='JSON string with symbol->bars mapping')
    parser.add_argument('--file', type=str, help='JSON file with bar data')
    args = parser.parse_args()
    
    if args.data:
        data = json.loads(args.data)
    elif args.file:
        with open(args.file) as f:
            data = json.load(f)
    else:
        print("Error: Provide --data or --file", file=sys.stderr)
        sys.exit(1)
    
    # Handle both formats: direct bars array or MCP response with 'bars' key
    if 'bars' in data:
        bars_data = data['bars']
    else:
        bars_data = data
    
    for symbol, bars in bars_data.items():
        closes = [b['c'] for b in bars]
        volumes = [b['v'] for b in bars]
        
        macd, signal, hist, hist_prev = macd_short(closes)
        vratio = vol_ratio(volumes)
        
        trend = 'UP' if hist > hist_prev else 'DOWN' if hist < hist_prev else 'FLAT'
        print(f"{symbol}: MACD={macd:.4f}, Signal={signal:.4f}, Hist={hist:.4f}, Hist_prev={hist_prev:.4f}, Trend={trend}, VolRatio={vratio:.2f}x")


if __name__ == '__main__':
    main()