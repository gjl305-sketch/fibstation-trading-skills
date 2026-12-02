#!/usr/bin/env python3
"""
Find top performing stocks from Yahoo Finance.
Uses yfinance library for reliable data fetching.
"""

import json
import sys
from typing import List, Dict, Any, Optional


def find_top_performing_stocks(limit: int = 10, period: str = "day") -> List[Dict[str, Any]]:
    """
    Fetch top performing stocks from Yahoo Finance.
    
    Note: Yahoo Finance doesn't provide a direct API for "top performers" by period.
    This function uses a workaround by fetching a broad universe of known major stocks
    and sorting by daily change percentage.
    
    Args:
        limit: Number of top performers to return (default: 10)
        period: Time period - "day", "week", "month", "year" (default: "day")
    
    Returns:
        List of stock objects with symbol, name, price, change, change_percent, volume, market_cap
    """
    try:
        import yfinance as yf
    except ImportError:
        return [{"error": "yfinance not installed. Run: pip install yfinance"}]
    
    # Broad universe of US stocks to scan for gainers
    universe_symbols = get_universe_symbols()
    
    gainers = []
    for symbol in universe_symbols:
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            # Get current price and change
            current_price = info.get('currentPrice') or info.get('regularMarketPrice')
            prev_close = info.get('previousClose')
            
            if current_price is not None and prev_close is not None and prev_close > 0:
                change = current_price - prev_close
                change_pct = (change / prev_close) * 100
                
                gainers.append({
                    'symbol': symbol,
                    'name': info.get('shortName', info.get('longName', symbol)),
                    'price': current_price,
                    'change': round(change, 2),
                    'change_percent': round(change_pct, 2),
                    'volume': info.get('regularMarketVolume', 0),
                    'market_cap': info.get('marketCap', 0),
                })
        except Exception:
            continue
    
    # Sort by change_percent descending (top gainers)
    gainers.sort(key=lambda x: x['change_percent'], reverse=True)
    
    return gainers[:limit]


def get_universe_symbols() -> List[str]:
    """Get a broad universe of US stock symbols to scan for gainers."""
    # Major indices components + popular stocks (cleaned of deprecated symbols)
    return [
        # S&P 500 major components
        'AAPL', 'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'NVDA', 'TSLA', 'META', 'BRK-B', 'UNH',
        'JNJ', 'V', 'XOM', 'WMT', 'JPM', 'MA', 'PG', 'CVX', 'HD', 'LLY',
        'ABBV', 'PEP', 'KO', 'AVGO', 'COST', 'MRK', 'TMO', 'CSCO', 'ACN', 'DHR',
        'VZ', 'ADBE', 'NFLX', 'CRM', 'NKE', 'TXN', 'ABT', 'INTC', 'QCOM', 'AMD',
        'PYPL', 'UPS', 'HON', 'ORCL', 'BMY', 'LOW', 'T', 'AMGN', 'SBUX', 'INTU',
        'ISRG', 'GILD', 'MDT', 'ADP', 'LMT', 'VRTX', 'REGN', 'CVS', 'CI', 'ZTS',
        'SO', 'DUK', 'BDX', 'MO', 'PLD', 'CMCSA', 'MMM', 'CL', 'ICE', 'EQIX',
        'CSX', 'APD', 'SHW', 'FIS', 'FISV', 'TGT', 'APH', 'MMC', 'NOC', 'TJX',
        # Nasdaq 100 additional
        'ASML', 'ADI', 'MU', 'LRCX', 'KLAC', 'SNPS', 'CDNS', 'MCHP', 'CTSH', 'FTNT',
        'MAR', 'ROST', 'ODFL', 'EXC', 'XEL', 'FAST', 'PCAR', 'CPRT', 'PAYX', 'VRSK',
        # Dow Jones
        'DOW', 'CAT', 'BA', 'MMM', 'GS', 'TRV', 'AXP', 'IBM', 'WBA', 'DIS',
        # Popular momentum/growth
        'RBLX', 'PLTR', 'SNOW', 'CRWD', 'ZS', 'OKTA', 'DDOG', 'NET', 'ESTC', 'MDB',
        'UPST', 'AFRM', 'COIN', 'HOOD', 'SOFI', 'RKLB', 'SPCE', 'NIO', 'LCID', 'RIVN',
        # Biotech/Healthcare
        'BNTX', 'MRNA', 'NVAX', 'INO', 'VAX', 'OCGN', 'SRNE', 'CYDY', 'GNUS', 'INOV',
        # Small caps / meme (liquid ones)
        'GME', 'AMC', 'BBBY', 'EXPR', 'KOSS', 'NAKD', 'SNDL', 'TLRY', 'CGC', 'ACB',
    ]


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Find top performing stocks from Yahoo Finance')
    parser.add_argument('--limit', type=int, default=10, help='Number of stocks to return')
    parser.add_argument('--period', choices=['day', 'week', 'month', 'year'], default='day', help='Time period')
    parser.add_argument('--json', action='store_true', help='Output as JSON')
    
    args = parser.parse_args()
    
    stocks = find_top_performing_stocks(limit=args.limit, period=args.period)
    
    if args.json:
        print(json.dumps(stocks, indent=2))
    else:
        print(f"Top {args.limit} performers ({args.period}):")
        print("-" * 95)
        print(f"{'Symbol':<8} {'Name':<30} {'Price':>10} {'Change':>10} {'Chg%':>8} {'Volume':>14} {'Market Cap':>14}")
        print("-" * 95)
        for stock in stocks:
            if 'error' in stock:
                print(f"Error: {stock['error']}")
            else:
                mc = stock['market_cap']
                mc_str = f"${mc/1e9:.1f}B" if mc >= 1e9 else (f"${mc/1e6:.1f}M" if mc >= 1e6 else f"${mc:,.0f}")
                print(f"{stock['symbol']:<8} {stock['name'][:30]:<30} ${stock['price']:>9.2f} ${stock['change']:>+9.2f} {stock['change_percent']:>+7.2f}% {stock['volume']:>14,} {mc_str:>14}")


if __name__ == '__main__':
    main()