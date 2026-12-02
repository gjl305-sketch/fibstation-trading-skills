#!/usr/bin/env python3
"""Run a backtest for a symbol+timeframe and visualize results."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))
import argparse
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def main():
    parser = argparse.ArgumentParser(description="Run fractal pattern backtest")
    parser.add_argument("--symbol", "-s", default="QQQ", help="Symbol to backtest")
    parser.add_argument("--timeframe", "-t", default="1d", choices=["1d", "1wk", "1mo"], help="Timeframe")
    parser.add_argument("--start", default="2009-01-01", help="Start date")
    parser.add_argument("--min-confidence", type=float, default=0.5, help="Min pattern confidence")
    parser.add_argument("--chart", action="store_true", help="Generate chart after backtest")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"BACKTEST — {args.symbol} {args.timeframe}")
    print(f"Range: {args.start} to {datetime.now().strftime('%Y-%m-%d')}")
    print(f"{'='*60}\n")

    from scripts.backtest.backtest_engine import run_backtest, export_results
    from scripts.backtest.data_pipeline import download_data

    # Check data exists
    df = download_data(args.symbol, args.timeframe)
    print(f"Data: {len(df)} bars from {df['timestamp'].min()} to {df['timestamp'].max()}")

    # Run backtest
    result = run_backtest(args.symbol, args.timeframe, args.start,
                          datetime.now().strftime("%Y-%m-%d"), args.min_confidence)

    print(f"\nResults:")
    print(f"  Total trades:  {result.total_trades}")
    print(f"  Win rate 1bar: {result.win_rate_1bar}%")
    print(f"  Win rate 5bar: {result.win_rate_5bar}%")
    print(f"  Win rate 20bar: {result.win_rate_20bar}%")
    print(f"  Win rate 60bar: {result.win_rate_60bar}%")
    print(f"  Avg return 5bar: {result.avg_return_5bar}%")
    print(f"  Sharpe ratio: {result.sharpe_ratio}")

    print(f"\nBy pattern type:")
    for ptype, stats in result.by_pattern_type.items():
        print(f"  {ptype:20s}: {stats['count']} trades, WR20={stats['win_rate_20bar']}%")

    # Export
    export_results({args.symbol: {args.timeframe: result}})
    print(f"\nResults exported to scripts/backtest/backtest_results/")

    # Chart
    if args.chart and result.total_trades > 0:
        from scripts.backtest.viz.pattern_charts import plot_backtest_summary
        import json, dataclasses
        plot_backtest_summary(dataclasses.asdict(result), args.symbol,
                            f"{args.symbol}_{args.timeframe}_backtest.png")

if __name__ == "__main__":
    main()