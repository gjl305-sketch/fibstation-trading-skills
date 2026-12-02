#!/usr/bin/env python3
"""
Performance Analyzer - Calculate trading performance metrics.
Provides comprehensive analytics: win rate, expectancy, Sharpe, Sortino, max drawdown, etc.
"""

import asyncio
import json
import sys
import math
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict
from pathlib import Path
import statistics

from scripts.trade_importer import Trade, TradeImporter


@dataclass
class PerformanceMetrics:
    """Comprehensive performance metrics."""
    # Basic counts
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    breakeven_trades: int = 0
    
    # PnL
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    net_profit: float = 0.0
    
    # Rates
    win_rate: float = 0.0
    loss_rate: float = 0.0
    
    # Averages
    avg_win: float = 0.0
    avg_loss: float = 0.0
    avg_trade: float = 0.0
    
    # Ratios
    profit_factor: float = 0.0
    expectancy: float = 0.0
    expectancy_per_trade: float = 0.0
    
    # Risk metrics
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    max_runup: float = 0.0
    
    # Sharpe/Sortino
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    
    # Streaks
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0
    current_streak: int = 0
    
    # Time metrics
    avg_hold_time: float = 0.0  # hours
    avg_winning_hold: float = 0.0
    avg_losing_hold: float = 0.0
    
    # By period
    daily_pnl: Dict[str, float] = None
    monthly_pnl: Dict[str, float] = None
    
    # R-multiples
    r_multiples: List[float] = None
    expectancy_r: float = 0.0
    
    def __post_init__(self):
        if self.daily_pnl is None:
            self.daily_pnl = {}
        if self.monthly_pnl is None:
            self.monthly_pnl = {}
        if self.r_multiples is None:
            self.r_multiples = []


class PerformanceAnalyzer:
    """Analyze trading performance from trade data."""
    
    def __init__(self, trades: List = None):
        self.trades = trades or []
        self.metrics = PerformanceMetrics()
        
    def load_trades(self, trades: List):
        """Load trades for analysis."""
        self.trades = trades
        
    def analyze(self, risk_free_rate: float = 0.02) -> PerformanceMetrics:
        """Run complete performance analysis."""
        if not self.trades:
            return self.metrics
            
        # Filter closed trades with PnL
        closed_trades = [t for t in self.trades if t.pnl is not None]
        if not closed_trades:
            return self.metrics
            
        # Basic counts
        self.metrics.total_trades = len(closed_trades)
        self.metrics.winning_trades = len([t for t in closed_trades if t.pnl > 0])
        self.metrics.losing_trades = len([t for t in closed_trades if t.pnl < 0])
        self.metrics.breakeven_trades = len([t for t in closed_trades if t.pnl == 0])
        
        # PnL
        wins = [t for t in closed_trades if t.pnl > 0]
        losses = [t for t in closed_trades if t.pnl < 0]
        
        self.metrics.gross_profit = sum(t.pnl for t in wins)
        self.metrics.gross_loss = abs(sum(t.pnl for t in losses))
        self.metrics.net_profit = sum(t.pnl for t in closed_trades)
        
        # Rates
        if self.metrics.total_trades > 0:
            self.metrics.win_rate = self.metrics.winning_trades / self.metrics.total_trades * 100
            self.metrics.loss_rate = self.metrics.losing_trades / self.metrics.total_trades * 100
        
        # Averages
        if wins:
            self.metrics.avg_win = statistics.mean([t.pnl for t in wins])
        if losses:
            self.metrics.avg_loss = statistics.mean([t.pnl for t in losses])
        self.metrics.avg_trade = statistics.mean([t.pnl for t in closed_trades])
        
        # Ratios
        if self.metrics.gross_loss > 0:
            self.metrics.profit_factor = self.metrics.gross_profit / self.metrics.gross_loss
        if self.metrics.total_trades > 0:
            self.metrics.expectancy = self.metrics.net_profit / self.metrics.total_trades
            self.metrics.expectancy_per_trade = self.metrics.expectancy
            
        # R-multiples (assuming 1R = avg loss)
        if losses:
            avg_loss = abs(self.metrics.avg_loss)
            self.metrics.r_multiples = [t.pnl / avg_loss for t in closed_trades if avg_loss > 0]
            if self.metrics.r_multiples:
                self.metrics.expectancy_r = statistics.mean(self.metrics.r_multiples)
        
        # Drawdown analysis
        self._calculate_drawdown(closed_trades)
        
        # Sharpe/Sortino
        self._calculate_ratios(closed_trades, risk_free_rate=0.02)
        
        # Streaks
        self._calculate_streaks(closed_trades)
        
        # Hold times
        self._calculate_hold_times(closed_trades)
        
        # Period analysis
        self._calculate_period_pnl(closed_trades)
        
        return self.metrics
    
    def _calculate_drawdown(self, trades: List[Trade]):
        """Calculate max drawdown from equity curve."""
        equity = 0
        peak = 0
        max_dd = 0
        max_dd_pct = 0
        max_ru = 0
        
        for trade in sorted(trades, key=lambda t: t.exit_time or datetime.now(timezone.utc)):
            equity += trade.pnl
            if equity > peak:
                peak = equity
            dd = peak - equity
            if dd > max_dd:
                max_dd = dd
            if peak > 0:
                dd_pct = (dd / peak) * 100
                if dd_pct > max_dd_pct:
                    max_dd_pct = dd_pct
            if equity > max_ru:
                max_ru = equity
                
        self.metrics.max_drawdown = max_dd
        self.metrics.max_drawdown_pct = max_dd_pct
        self.metrics.max_runup = max_ru
    
    def _calculate_ratios(self, trades: List[Trade], risk_free_rate: float = 0.02):
        """Calculate Sharpe and Sortino ratios."""
        if len(trades) < 2:
            return
            
        # Daily returns (approximate)
        returns = [t.pnl for t in trades]
        
        # Annualized return
        mean_return = statistics.mean(returns)
        std_return = statistics.stdev(returns) if len(returns) > 1 else 0
        
        # Annualize (assuming 252 trading days, ~trades per day)
        trades_per_day = max(1, len(trades) / 252)
        annual_return = mean_return * trades_per_day
        annual_std = std_return * math.sqrt(trades_per_day)
        
        if annual_std > 0:
            self.metrics.sharpe_ratio = (annual_return - risk_free_rate) / annual_std
            
        # Sortino (downside deviation)
        negative_returns = [r for r in returns if r < 0]
        if negative_returns:
            downside_std = statistics.stdev(negative_returns) if len(negative_returns) > 1 else 0
            annual_downside = downside_std * math.sqrt(trades_per_day)
            if annual_downside > 0:
                self.metrics.sortino_ratio = (annual_return - risk_free_rate) / annual_downside
    
    def _calculate_streaks(self, trades: List[Trade]):
        """Calculate win/loss streaks."""
        max_wins = max_losses = current = 0
        current_type = None
        
        for trade in sorted(trades, key=lambda t: t.exit_time or datetime.now()):
            is_win = trade.pnl > 0
            is_loss = trade.pnl < 0
            
            if is_win:
                if current_type == 'win':
                    current += 1
                else:
                    current = 1
                    current_type = 'win'
                max_wins = max(max_wins, current)
            elif is_loss:
                if current_type == 'loss':
                    current += 1
                else:
                    current = 1
                    current_type = 'loss'
                max_losses = max(max_losses, current)
            else:
                current = 0
                current_type = None
                
        self.metrics.max_consecutive_wins = max_wins
        self.metrics.max_consecutive_losses = max_losses
        self.metrics.current_streak = current if current_type else 0
    
    def _calculate_hold_times(self, trades: List[Trade]):
        """Calculate average hold times."""
        hold_times = []
        winning_holds = []
        losing_holds = []
        
        for trade in trades:
            if trade.exit_time and trade.entry_time:
                hold_hours = (trade.exit_time - trade.entry_time).total_seconds() / 3600
                hold_times.append(hold_hours)
                if trade.pnl > 0:
                    winning_holds.append(hold_hours)
                elif trade.pnl < 0:
                    losing_holds.append(hold_hours)
                    
        if hold_times:
            self.metrics.avg_hold_time = statistics.mean(hold_times)
        if winning_holds:
            self.metrics.avg_winning_hold = statistics.mean(winning_holds)
        if losing_holds:
            self.metrics.avg_losing_hold = statistics.mean(losing_holds)
    
    def _calculate_period_pnl(self, trades: List[Trade]):
        """Calculate PnL by day and month."""
        daily = defaultdict(float)
        monthly = defaultdict(float)
        
        for trade in trades:
            if trade.exit_time and trade.pnl is not None:
                day_key = trade.exit_time.strftime('%Y-%m-%d')
                month_key = trade.exit_time.strftime('%Y-%m')
                daily[day_key] += trade.pnl
                monthly[month_key] += trade.pnl
                
        self.metrics.daily_pnl = dict(daily)
        self.metrics.monthly_pnl = dict(monthly)
    
    def get_trade_analysis(self) -> Dict:
        """Get detailed trade analysis."""
        closed = [t for t in self.trades if t.pnl is not None]
        
        # By symbol
        by_symbol = defaultdict(list)
        for t in closed:
            by_symbol[t.symbol].append(t)
            
        symbol_stats = {}
        for symbol, trades in by_symbol.items():
            wins = [t for t in trades if t.pnl > 0]
            losses = [t for t in trades if t.pnl < 0]
            symbol_stats[symbol] = {
                'trades': len(trades),
                'wins': len(wins),
                'losses': len(losses),
                'win_rate': len(wins) / len(trades) * 100 if trades else 0,
                'net_pnl': sum(t.pnl for t in trades),
                'avg_win': statistics.mean([t.pnl for t in wins]) if wins else 0,
                'avg_loss': statistics.mean([t.pnl for t in losses]) if losses else 0,
            }
            
        # By strategy
        by_strategy = defaultdict(list)
        for t in closed:
            if t.strategy:
                by_strategy[t.strategy].append(t)
                
        strategy_stats = {}
        for strategy, trades in by_strategy.items():
            wins = [t for t in trades if t.pnl > 0]
            losses = [t for t in trades if t.pnl < 0]
            strategy_stats[strategy] = {
                'trades': len(trades),
                'wins': len(wins),
                'net_pnl': sum(t.pnl for t in trades),
            }
            
        # By time of day
        by_hour = defaultdict(list)
        for t in closed:
            if t.entry_time:
                hour = t.entry_time.hour
                by_hour[hour].append(t)
                
        hour_stats = {}
        for hour, trades in by_hour.items():
            wins = [t for t in trades if t.pnl > 0]
            hour_stats[hour] = {
                'trades': len(trades),
                'win_rate': len(wins) / len(trades) * 100 if trades else 0,
                'net_pnl': sum(t.pnl for t in trades),
            }
            
        return {
            'by_symbol': symbol_stats,
            'by_strategy': strategy_stats,
            'by_hour': hour_stats,
        }
    
    def to_dict(self) -> Dict:
        """Convert metrics to dictionary."""
        return asdict(self.metrics)


class PerformanceAnalyzerCLI:
    """CLI interface for performance analysis."""
    
    def __init__(self):
        self.importer = TradeImporter()
        self.analyzer = PerformanceAnalyzer()
        
    async def run(self, args):
        """Run analysis from CLI."""
        # Import trades
        if args.source == 'alpaca':
            with open(args.input) as f:
                data = json.load(f)
            activities = data if isinstance(data, list) else data.get('activities', [])
            self.importer.import_alpaca(activities)
        elif args.source == 'moomoo':
            with open(args.input) as f:
                data = json.load(f)
            updates = data if isinstance(data, list) else data.get('order_updates', [])
            self.importer.import_moomoo(updates)
        elif args.source == 'tradier':
            with open(args.input) as f:
                data = json.load(f)
            orders = data if isinstance(data, list) else data.get('orders', [])
            self.importer.import_tradier(orders)
        elif args.source == 'csv':
            self.importer.import_csv(args.input)
        elif args.source == 'json':
            self.importer.import_json(args.input)
            
        trades = self.importer.get_all_trades()
        self.analyzer.load_trades(trades)
        
        # Analyze
        metrics = self.analyzer.analyze()
        analysis = self.analyzer.get_trade_analysis()
        
        # Output
        result = {
            'metrics': metrics.to_dict(),
            'analysis': analysis,
            'trade_count': len(trades),
        }
        
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2, default=str)
            print(f"Results saved to {args.output}")
        else:
            print(json.dumps(result, indent=2, default=str))


async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Performance Analyzer')
    parser.add_argument('--source', choices=['alpaca', 'moomoo', 'tradier', 'csv', 'json'], required=True)
    parser.add_argument('--input', required=True, help='Input file')
    parser.add_argument('--output', help='Output file (JSON)')
    
    args = parser.parse_args()
    
    cli = PerformanceAnalyzerCLI()
    await cli.run(args)


if __name__ == '__main__':
    asyncio.run(main())