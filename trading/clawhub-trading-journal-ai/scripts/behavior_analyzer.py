#!/usr/bin/env python3
"""
Behavior Analyzer - Detect behavioral patterns in trading.
Identifies common biases, mistakes, and behavioral patterns.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict
from pathlib import Path
import statistics

from scripts.trade_importer import Trade, TradeImporter


@dataclass
class BehavioralPattern:
    """A detected behavioral pattern."""
    pattern_name: str
    severity: str  # low, medium, high, critical
    description: str
    evidence: List[str]
    trades_involved: List[str]
    recommendation: str
    category: str  # risk, psychology, execution, timing


class BehaviorAnalyzer:
    """Analyze trading behavior for patterns and biases."""
    
    def __init__(self, trades: List = None):
        self.trades = trades or []
        self.patterns: List[BehavioralPattern] = []
        
    def load_trades(self, trades: List):
        """Load trades for analysis."""
        self.trades = trades
        self.patterns = []
        
    def analyze(self) -> List[BehavioralPattern]:
        """Run complete behavioral analysis."""
        if not self.trades:
            return self.patterns
            
        closed_trades = [t for t in self.trades if t.pnl is not None]
        if not closed_trades:
            return self.patterns
            
        self.patterns = []
        
        # Run all pattern detectors
        self._detect_revenge_trading(closed_trades)
        self._detect_overtrading(closed_trades)
        self._detect_hesitation(closed_trades)
        self._detect_fomo(closed_trades)
        self._detect_revenge_after_loss(closed_trades)
        self._detect_holding_losers(closed_trades)
        self._detect_cutting_winners_short(closed_trades)
        self._detect_position_sizing_inconsistency(closed_trades)
        self._detect_time_of_day_bias(closed_trades)
        self._detect_symbol_obsession(closed_trades)
        self._detect_strategy_drift(closed_trades)
        self._detect_risk_creep(closed_trades)
        self._detect_martingale_behavior(closed_trades)
        self._detect_revenge_after_win(closed_trades)
        self._detect_overconfidence(closed_trades)
        
        # Sort by severity
        severity_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        self.patterns.sort(key=lambda p: severity_order.get(p.severity, 4))
        
        return self.patterns
    
    def _add_pattern(self, name: str, severity: str, description: str, 
                     evidence: List[str], trades: List[str], 
                     recommendation: str, category: str):
        """Add a detected pattern."""
        self.patterns.append(BehavioralPattern(
            pattern_name=name,
            severity=severity,
            description=description,
            evidence=evidence,
            trades_involved=trades,
            recommendation=recommendation,
            category=category
        ))
    
    def _detect_revenge_trading(self, trades: List[Trade]):
        """Detect revenge trading - increasing size after losses."""
        # Look for trades with increased size after a loss
        for i in range(1, len(trades)):
            prev = trades[i-1]
            curr = trades[i]
            
            if prev.pnl < 0 and curr.quantity > prev.quantity * 1.5:
                self._add_pattern(
                    "Revenge Trading",
                    "high",
                    f"Increased position size by {curr.quantity/prev.quantity:.1f}x after a loss",
                    [
                        f"Previous trade {prev.symbol} {prev.side} {prev.quantity} @ {prev.entry_price} -> PnL: ${prev.pnl:.2f}",
                        f"Next trade: {curr.symbol} {curr.side} {curr.quantity} @ {curr.entry_price}",
                        f"Size increase: {curr.quantity/prev.quantity:.1f}x"
                    ],
                    [prev.trade_id, curr.trade_id],
                    "After a loss, reduce position size or take a break. Never increase size to 'make back' losses.",
                    "risk"
                )
    
    def _detect_overtrading(self, trades: List[Trade]):
        """Detect overtrading - too many trades in short period."""
        # Check trades per day
        by_day = defaultdict(list)
        for t in trades:
            if t.entry_time:
                day = t.entry_time.date()
                by_day[day].append(t)
                
        for day, day_trades in by_day.items():
            if len(day_trades) > 10:  # Configurable threshold
                total_pnl = sum(t.pnl for t in day_trades if t.pnl)
                win_rate = len([t for t in day_trades if t.pnl > 0]) / len(day_trades) * 100
                self._add_pattern(
                    "Overtrading",
                    "high" if len(day_trades) > 20 else "medium",
                    f"Executed {len(day_trades)} trades in a single day ({day})",
                    [
                        f"Trades: {len(day_trades)}",
                        f"Net PnL: ${sum(t.pnl for t in day_trades if t.pnl):.2f}",
                        f"Win rate: {win_rate:.1f}%",
                        f"Symbols: {', '.join(set(t.symbol for t in day_trades))}"
                    ],
                    [t.trade_id for t in day_trades],
                    "Set a daily trade limit (e.g., max 5-8 trades/day). Take breaks after 3 losses.",
                    "execution"
                )
    
    def _detect_hesitation(self, trades: List[Trade]):
        """Detect hesitation - missing good entries or exiting too early."""
        # Look for patterns where trader exits winners very quickly
        quick_wins = [t for t in trades if t.pnl > 0 and t.exit_time and t.entry_time 
                      and (t.exit_time - t.entry_time).total_seconds() < 300]  # < 5 min
        
        if len(quick_wins) > len(trades) * 0.3:  # > 30% of trades
            self._add_pattern(
                "Cutting Winners Short (Hesitation)",
                "medium",
                f"{len(quick_wins)}/{len(trades)} winning trades exited in < 5 minutes",
                [
                    f"Quick exits: {len(quick_wins)} trades",
                    f"Avg hold time: {statistics.mean([(t.exit_time - t.entry_time).total_seconds()/60 for t in quick_wins if t.exit_time and t.entry_time]):.1f} min",
                    f"Symbols: {', '.join(set(t.symbol for t in quick_wins))}"
                ],
                [t.trade_id for t in quick_wins],
                "Set minimum hold time rules. Use trailing stops instead of fixed time exits. Trust your analysis.",
                "psychology"
            )
    
    def _detect_fomo(self, trades: List[Trade]):
        """Detect FOMO - chasing price after big moves."""
        # Look for entries near highs of day
        # This would need market data - simplified version looks for rapid entries after price spikes
        pass  # Would need market data integration
    
    def _detect_revenge_after_loss(self, trades: List[Trade]):
        """Detect immediate re-entry in same symbol after loss."""
        for i in range(1, len(trades)):
            prev = trades[i-1]
            curr = trades[i]
            
            if (prev.pnl < 0 and curr.symbol == prev.symbol and 
                curr.entry_time and prev.exit_time and
                (curr.entry_time - prev.exit_time).total_seconds() < 1800):  # 30 min
                self._add_pattern(
                    "Immediate Re-entry After Loss",
                    "high",
                    f"Re-entered {curr.symbol} within 30 minutes of a loss",
                    [
                        f"Loss trade: {prev.symbol} PnL: ${prev.pnl:.2f}",
                        f"Re-entry: {curr.symbol} {curr.side} {curr.quantity} @ {curr.entry_price}",
                        f"Time gap: {(curr.entry_time - prev.exit_time).total_seconds()/60:.1f} min"
                    ],
                    [prev.trade_id, curr.trade_id],
                    "Enforce a cooldown period (e.g., 1 hour) before re-entering same symbol after a loss.",
                    "risk"
                )
    
    def _detect_holding_losers(self, trades: List[Trade]):
        """Detect holding losers too long (disposition effect)."""
        long_holds_losers = [t for t in trades if t.pnl < 0 and t.exit_time and t.entry_time
                           and (t.exit_time - t.entry_time).total_seconds() > 7200]  # > 2 hours
        
        if len(long_holds_losers) > len(trades) * 0.2:
            avg_hold = statistics.mean([
                (t.exit_time - t.entry_time).total_seconds()/3600 
                for t in long_holds_losers if t.exit_time and t.entry_time
            ])
            self._add_pattern(
                "Holding Losers Too Long",
                "high",
                f"{len(long_holds_losers)}/{len(trades)} losing trades held > 2 hours",
                [
                    f"Long hold losers: {len(long_holds_losers)}",
                    f"Avg hold time: {avg_hold:.1f} hours",
                    f"Total loss: ${sum(t.pnl for t in long_holds_losers):.2f}"
                ],
                [t.trade_id for t in long_holds_losers],
                "Set hard stop-loss at entry. Never move stops against you. Max hold time for losers: 30-60 min.",
                "risk"
            )
    
    def _detect_cutting_winners_short(self, trades: List[Trade]):
        """Detect cutting winners short (disposition effect)."""
        quick_wins = [t for t in trades if t.pnl > 0 and t.exit_time and t.entry_time
                      and (t.exit_time - t.entry_time).total_seconds() < 1800]  # < 30 min
        winners = [t for t in trades if t.pnl > 0]
        
        if winners and len(quick_wins) > len(winners) * 0.5:
            self._add_pattern(
                "Cutting Winners Short",
                "high",
                f"{len(quick_wins)}/{len(winners)} winning trades exited in < 30 minutes",
                [
                    f"Quick wins: {len(quick_wins)}/{len(winners)}",
                    f"Avg winner hold: {statistics.mean([(t.exit_time - t.entry_time).total_seconds()/60 for t in quick_wins if t.exit_time and t.entry_time]):.1f} min",
                    f"Potential missed profit: ${sum(t.pnl * 2 for t in quick_wins):.2f} (est.)"
                ],
                [t.trade_id for t in quick_wins],
                "Use trailing stops or scale-out rules. Minimum hold time for winners: 30-60 min. Let profits run.",
                "psychology"
            )
    
    def _detect_position_sizing_inconsistency(self, trades: List[Trade]):
        """Detect inconsistent position sizing."""
        quantities = [t.quantity for t in trades if t.quantity > 0]
        if len(quantities) > 5:
            cv = statistics.stdev(quantities) / statistics.mean(quantities) if statistics.mean(quantities) > 0 else 0
            if cv > 0.5:  # Coefficient of variation > 50%
                self._add_pattern(
                    "Inconsistent Position Sizing",
                    "medium",
                    f"Position sizes vary significantly (CV: {cv:.1%})",
                    [
                        f"Min size: {min(quantities)}",
                        f"Max size: {max(quantities)}",
                        f"Mean: {statistics.mean(quantities):.1f}",
                        f"StdDev: {statistics.stdev(quantities):.1f}",
                        f"CV: {cv:.1%}"
                    ],
                    [t.trade_id for t in trades if t.quantity in [min(quantities), max(quantities)]],
                    "Define position sizing rules (e.g., fixed % of equity, fixed risk per trade). Use a position size calculator.",
                    "risk"
                )
    
    def _detect_time_of_day_bias(self, trades: List[Trade]):
        """Detect poor performance at certain times."""
        by_hour = defaultdict(list)
        for t in trades:
            if t.entry_time:
                by_hour[t.entry_time.hour].append(t)
                
        for hour, hour_trades in by_hour.items():
            if len(hour_trades) >= 5:
                win_rate = len([t for t in hour_trades if t.pnl > 0]) / len(hour_trades) * 100
                net_pnl = sum(t.pnl for t in hour_trades if t.pnl)
                
                if win_rate < 30 and net_pnl < 0:  # Poor performance
                    self._add_pattern(
                        f"Poor Performance at {hour}:00",
                        "medium",
                        f"Trades at {hour}:00 have {win_rate:.1f}% win rate and ${net_pnl:.2f} net loss",
                        [
                            f"Hour: {hour}:00",
                            f"Trades: {len(hour_trades)}",
                            f"Win rate: {win_rate:.1f}%",
                            f"Net PnL: ${net_pnl:.2f}"
                        ],
                        [t.trade_id for t in hour_trades],
                        f"Avoid trading at {hour}:00 or reduce size significantly. Review market conditions at this hour.",
                        "timing"
                    )
    
    def _detect_symbol_obsession(self, trades: List[Trade]):
        """Detect over-trading specific symbols."""
        by_symbol = defaultdict(list)
        for t in trades:
            by_symbol[t.symbol].append(t)
            
        for symbol, sym_trades in by_symbol.items():
            if len(sym_trades) > len(trades) * 0.3:  # > 30% of trades in one symbol
                net_pnl = sum(t.pnl for t in sym_trades if t.pnl)
                win_rate = len([t for t in sym_trades if t.pnl > 0]) / len(sym_trades) * 100
                
                self._add_pattern(
                    f"Symbol Obsession: {symbol}",
                    "medium" if win_rate > 50 else "high",
                    f"{len(sym_trades)}/{len(trades)} trades in {symbol} ({len(sym_trades)/len(trades)*100:.1f}%)",
                    [
                        f"Symbol: {symbol}",
                        f"Trades: {len(sym_trades)} ({len(sym_trades)/len(trades)*100:.1f}%)",
                        f"Net PnL: ${sum(t.pnl for t in sym_trades if t.pnl):.2f}",
                        f"Win rate: {len([t for t in sym_trades if t.pnl > 0])/len(sym_trades)*100:.1f}%"
                    ],
                    [t.trade_id for t in sym_trades],
                    f"Diversify across symbols. Set max allocation per symbol (e.g., 20% of trades).",
                    "risk"
                )
    
    def _detect_strategy_drift(self, trades: List[Trade]):
        """Detect trading without a consistent strategy."""
        strategies = [t.strategy for t in trades if t.strategy]
        if len(strategies) < len(trades) * 0.5:  # < 50% have strategy tags
            self._add_pattern(
                "Missing Strategy Tags",
                "medium",
                f"Only {len(strategies)}/{len(trades)} trades have strategy tags",
                [
                    f"Tagged trades: {len(strategies)}",
                    f"Untagged trades: {len(trades) - len(strategies)}",
                    f"Strategies used: {', '.join(set(strategies))}"
                ],
                [t.trade_id for t in trades if not t.strategy],
                "Tag every trade with a strategy name. Review strategy performance monthly.",
                "execution"
            )
    
    def _detect_risk_creep(self, trades: List[Trade]):
        """Detect increasing risk over time."""
        # Check if position sizes or risk per trade increases over time
        dated_trades = [(t, t.entry_time) for t in trades if t.entry_time]
        dated_trades.sort(key=lambda x: x[1])
        
        if len(dated_trades) > 10:
            first_half = dated_trades[:len(dated_trades)//2]
            second_half = dated_trades[len(dated_trades)//2:]
            
            first_avg_qty = statistics.mean([t.quantity for t, _ in first_half])
            second_avg_qty = statistics.mean([t.quantity for t, _ in second_half])
            
            if second_avg_qty > first_avg_qty * 1.5:
                self._add_pattern(
                    "Risk Creep",
                    "high",
                    f"Average position size increased {second_avg_qty/first_avg_qty:.1f}x over time",
                    [
                        f"First half avg size: {first_avg_qty:.1f}",
                        f"Second half avg size: {second_avg_qty:.1f}",
                        f"Increase: {second_avg_qty/first_avg_qty:.1f}x"
                    ],
                    [t.trade_id for t, _ in second_half[:5]],
                    "Review position sizing rules weekly. Set max position size limits. Don't scale up after wins.",
                    "risk"
                )
    
    def _detect_martingale_behavior(self, trades: List[Trade]):
        """Detect martingale - doubling down after losses."""
        for i in range(1, len(trades)):
            prev = trades[i-1]
            curr = trades[i]
            
            if (prev.pnl < 0 and curr.symbol == prev.symbol and 
                curr.side == prev.side and
                curr.quantity >= prev.quantity * 1.8):  # ~2x size
                self._add_pattern(
                    "Martingale Behavior",
                    "critical",
                    f"Doubled position in {curr.symbol} after a loss",
                    [
                        f"Loss: {prev.symbol} {prev.quantity} @ {prev.entry_price} -> ${prev.pnl:.2f}",
                        f"Double down: {curr.symbol} {curr.quantity} @ {curr.entry_price}",
                        f"Size ratio: {curr.quantity/prev.quantity:.1f}x"
                    ],
                    [prev.trade_id, curr.trade_id],
                    "NEVER double down on losers. This is a account-blowing pattern. Set hard max position size.",
                    "risk"
                )
    
    def _detect_revenge_after_win(self, trades: List[Trade]):
        """Detect overconfidence after wins - increasing size after wins."""
        for i in range(1, len(trades)):
            prev = trades[i-1]
            curr = trades[i]
            
            if prev.pnl > 0 and curr.quantity > prev.quantity * 2:
                self._add_pattern(
                    "Overconfidence After Win",
                    "medium",
                    f"Increased position size {curr.quantity/prev.quantity:.1f}x after a win",
                    [
                        f"Win: {prev.symbol} +${prev.pnl:.2f}",
                        f"Next: {curr.symbol} {curr.quantity} @ {curr.entry_price}",
                        f"Size increase: {curr.quantity/prev.quantity:.1f}x"
                    ],
                    [prev.trade_id, curr.trade_id],
                    "Don't increase size after wins. Stick to position sizing rules regardless of recent PnL.",
                    "psychology"
                )
    
    def _detect_overconfidence(self, trades: List[Trade]):
        """Detect overconfidence patterns."""
        # Look for streak of wins followed by large loss
        sorted_trades = sorted(trades, key=lambda t: t.entry_time or datetime.now())
        
        win_streak = 0
        for i, t in enumerate(sorted_trades):
            if t.pnl > 0:
                win_streak += 1
            elif t.pnl < 0 and win_streak >= 3:
                # Check if this loss is larger than avg win
                avg_win = statistics.mean([x.pnl for x in sorted_trades if x.pnl > 0])
                if abs(t.pnl) > avg_win * 2:
                    self._add_pattern(
                        "Overconfidence - Large Loss After Win Streak",
                        "high",
                        f"Large loss (${t.pnl:.2f}) after {win_streak} consecutive wins",
                        [
                            f"Win streak: {win_streak} trades",
                            f"Avg win: ${avg_win:.2f}",
                            f"Loss: ${t.pnl:.2f} ({abs(t.pnl)/avg_win:.1f}x avg win)",
                            f"Symbol: {t.symbol}"
                        ],
                        [t.trade_id],
                        "After a win streak, reduce position size or take a break. Don't let euphoria drive decisions.",
                        "psychology"
                    )
                break
            else:
                win_streak = 0
    
    def get_summary(self) -> Dict:
        """Get summary of detected patterns."""
        by_severity = defaultdict(int)
        by_category = defaultdict(int)
        
        for p in self.patterns:
            by_severity[p.severity] += 1
            by_category[p.category] += 1
            
        return {
            'total_patterns': len(self.patterns),
            'by_severity': dict(by_severity),
            'by_category': dict(by_category),
            'patterns': [asdict(p) for p in self.patterns]
        }


async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Behavior Analyzer')
    parser.add_argument('--source', choices=['alpaca', 'moomoo', 'tradier', 'csv', 'json'], required=True)
    parser.add_argument('--input', required=True, help='Input file')
    parser.add_argument('--output', help='Output file (JSON)')
    
    args = parser.parse_args()
    
    importer = TradeImporter()
    
    if args.source == 'alpaca':
        with open(args.input) as f:
            data = json.load(f)
        activities = data if isinstance(data, list) else data.get('activities', [])
        importer.import_alpaca(activities)
    elif args.source == 'moomoo':
        with open(args.input) as f:
            data = json.load(f)
        updates = data if isinstance(data, list) else data.get('order_updates', [])
        importer.import_moomoo(updates)
    elif args.source == 'tradier':
        with open(args.input) as f:
            data = json.load(f)
        orders = data if isinstance(data, list) else data.get('orders', [])
        importer.import_tradier(orders)
    elif args.source == 'csv':
        importer.import_csv(args.input)
    elif args.source == 'json':
        importer.import_json(args.input)
        
    trades = importer.get_all_trades()
    
    analyzer = BehaviorAnalyzer(trades)
    analyzer.analyze()
    
    summary = analyzer.get_summary()
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        print(f"Results saved to {args.output}")
    else:
        print(json.dumps(summary, indent=2, default=str))


if __name__ == '__main__':
    asyncio.run(main())