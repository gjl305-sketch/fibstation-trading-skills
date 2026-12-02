#!/usr/bin/env python3
"""Run a live fractal scan + prediction for a symbol."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))
import argparse
from pathlib import Path
from datetime import datetime

# Ensure scripts/backtest is importable
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

def main():
    parser = argparse.ArgumentParser(description="Run live fractal scan + options prediction")
    parser.add_argument("--symbol", "-s", default="QQQ", help="Symbol to analyze (QQQ, TQQQ, SQQQ)")
    parser.add_argument("--show-chart", action="store_true", help="Generate chart image")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"FRACTAL OPTIONS SCAN — {args.symbol}")
    print(f"Time: {datetime.now().isoformat()}")
    print(f"{'='*60}\n")

    # 1. Build fractal map
    print("[1/3] Building fractal map...")
    from scripts.backtest.fractal_mapper import build_fractal_map, print_fractal_map
    fm = build_fractal_map(args.symbol)
    print_fractal_map(fm)

    # 2. Generate prediction
    print("[2/3] Generating prediction...")
    from scripts.backtest.prediction_model import PatternPredictionModel
    model = PatternPredictionModel()
    pred = model.predict_from_map(fm)
    if pred:
        print(f"\nPREDICTION: {pred.direction.upper()} @ {pred.confidence}% confidence")
        print(f"  Pattern:     {pred.pattern_name}")
        print(f"  Win rate:    {pred.historical_win_rate}% (historical)")
        print(f"  Alignment:   {pred.timeframe_alignment} timeframes")
        # Estimate strikes
        from scripts.backtest.options_selector import estimate_strike_from_move
        strikes = estimate_strike_from_move(
            underlying_price=0,  # Will be populated from map
            predicted_move_pct=pred.predicted_move_pct or 2.0,
            direction=pred.direction,
        )
        print(f"  Strikes:     {strikes}")
    else:
        print("  No clear prediction — consensus is neutral or no aligned patterns.")

    # 3. Option selection (delta play strategy)
        print("\n[3/3] Delta play strategy:")
        print(f"  Direction:   {pred.direction.upper()}")
        print(f"  Entry:       OTM options, delta 0.15-0.40, 30-45 DTE")
        print(f"  Exit:        Sell when profitable - no strike target needed")
        print(f"  Take profit: 25-50% premium captured")
        print(f"  Stop loss:   50% premium decay")
        print(f"  Max hold:    DTE - 10 days (before theta accelerates)")
        print(f"  Sizing:      Kelly-optimized, max 5 concurrent positions\n")

    if args.show_chart and fm.timeframes:
        print("Generating chart...")
        from scripts.backtest.viz.pattern_charts import plot_fibonacci_levels
        from scripts.backtest.fibonacci_detector import detect_swings
        from scripts.backtest.data_pipeline import download_data
        for tf_name in ["1d", "1wk"]:
            if tf_name in fm.timeframes:
                df = download_data(args.symbol, tf_name)
                if not df.empty:
                    swings = detect_swings(df)
                    fib_pairs = fm.timeframes[tf_name].fib_pairs
                    plot_fibonacci_levels(df, [], swings,
                        title=f"{args.symbol} {tf_name} — Fibonacci Levels",
                        save_name=f"{args.symbol}_{tf_name}_scan.png")

    print("Scan complete.")

if __name__ == "__main__":
    main()