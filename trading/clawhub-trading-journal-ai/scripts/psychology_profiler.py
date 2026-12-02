#!/usr/bin/env python3
"""
Psychology Profiler - Psychological profiling for traders.
Identifies cognitive biases, emotional patterns, and personality traits affecting trading.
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
import math

from scripts.trade_importer import Trade, TradeImporter


@dataclass
class BiasAssessment:
    """Cognitive bias assessment."""
    bias_name: str
    detected: bool
    confidence: float  # 0-1
    evidence: List[str]
    severity: str  # low, medium, high
    description: str
    mitigation: str


@dataclass
class EmotionalState:
    """Emotional state assessment."""
    state_name: str
    frequency: float  # percentage of trades
    avg_pnl: float
    description: str
    triggers: List[str]


@dataclass
class PersonalityProfile:
    """Trader personality profile."""
    trait: str
    score: float  # 0-100
    description: str
    trading_implications: List[str]


@dataclass
class PsychologyReport:
    """Complete psychology report."""
    trader_id: str
    analysis_date: str
    total_trades: int
    biases: List[BiasAssessment]
    emotional_states: List[EmotionalState]
    personality_traits: List[PersonalityProfile]
    risk_profile: Dict[str, Any]
    recommendations: List[str]
    summary: str


class PsychologyProfiler:
    """Psychological profiling for traders."""
    
    def __init__(self, trades: List = None):
        self.trades = trades or []
        self.report: Optional[PsychologyReport] = None
        
    def load_trades(self, trades: List):
        """Load trades for analysis."""
        self.trades = trades
        
    def analyze(self) -> PsychologyReport:
        """Run complete psychological profiling."""
        if not self.trades:
            return self._empty_report()
            
        closed_trades = [t for t in self.trades if t.pnl is not None]
        if not closed_trades:
            return self._empty_report()
            
        # Detect biases
        biases = self._detect_biases(closed_trades)
        
        # Analyze emotional states
        emotional_states = self._analyze_emotional_states(closed_trades)
        
        # Profile personality
        personality_traits = self._profile_personality(closed_trades)
        
        # Risk profile
        risk_profile = self._assess_risk_profile(closed_trades)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(biases, emotional_states, personality_traits, risk_profile)
        
        # Summary
        summary = self._generate_summary(biases, emotional_states, personality_traits, risk_profile)
        
        self.report = PsychologyReport(
            trader_id=f"trader_{datetime.now().strftime('%Y%m%d')}",
            analysis_date=datetime.now(timezone.utc).isoformat(),
            total_trades=len(closed_trades),
            biases=biases,
            emotional_states=emotional_states,
            personality_traits=personality_traits,
            risk_profile=risk_profile,
            recommendations=recommendations,
            summary=summary
        )
        
        return self.report
    
    def _empty_report(self) -> PsychologyReport:
        return PsychologyReport(
            trader_id="empty",
            analysis_date=datetime.now(timezone.utc).isoformat(),
            total_trades=0,
            biases=[],
            emotional_states=[],
            personality_traits=[],
            risk_profile={},
            recommendations=["No trades to analyze"],
            summary="No trade data available for psychological profiling."
        )
    
    def _detect_biases(self, trades: List) -> List[BiasAssessment]:
        """Detect cognitive biases in trading behavior."""
        biases = []
        
        # 1. Disposition Effect - selling winners too early, holding losers too long
        winners = [t for t in trades if t.pnl > 0]
        losers = [t for t in trades if t.pnl < 0]
        
        winner_holds = []
        loser_holds = []
        
        for t in winners:
            if t.exit_time and t.entry_time:
                hold_hours = (t.exit_time - t.entry_time).total_seconds() / 3600
                winner_holds.append(hold_hours)
                
        for t in losers:
            if t.exit_time and t.entry_time:
                hold_hours = (t.exit_time - t.entry_time).total_seconds() / 3600
                loser_holds.append(hold_hours)
        
        if winner_holds and loser_holds:
            avg_winner_hold = statistics.mean(winner_holds)
            avg_loser_hold = statistics.mean(loser_holds)
            
            if avg_loser_hold > avg_winner_hold * 2:
                biases.append(BiasAssessment(
                    bias_name="Disposition Effect",
                    detected=True,
                    confidence=0.8,
                    evidence=[
                        f"Avg winner hold: {avg_winner_hold:.1f} hours",
                        f"Avg loser hold: {avg_loser_hold:.1f} hours",
                        f"Ratio: {avg_loser_hold/avg_winner_hold:.1f}x"
                    ],
                    severity="high",
                    description="Holding losing positions significantly longer than winning positions. Classic disposition effect.",
                    mitigation="Set fixed stop-loss at entry. Use trailing stops for winners. Never move stops against you."
                ))
            else:
                biases.append(BiasAssessment(
                    bias_name="Disposition Effect",
                    detected=False,
                    confidence=0.5,
                    evidence=[],
                    severity="low",
                    description="No significant disposition effect detected.",
                    mitigation="Continue monitoring."
                ))
        
        # 2. Overconfidence - large positions after wins
        # Check for size increase after winning streaks
        sorted_trades = sorted(trades, key=lambda t: t.entry_time or datetime.now())
        
        for i in range(2, len(sorted_trades)):
            if (sorted_trades[i-2].pnl > 0 and sorted_trades[i-1].pnl > 0 and 
                sorted_trades[i].quantity > sorted_trades[i-1].quantity * 2):
                biases.append(BiasAssessment(
                    bias_name="Overconfidence Bias",
                    detected=True,
                    confidence=0.7,
                    evidence=[
                        f"Two consecutive wins followed by {sorted_trades[i].quantity/sorted_trades[i-1].quantity:.1f}x size increase",
                        f"Win 1: {sorted_trades[i-2].symbol} +${sorted_trades[i-2].pnl:.2f}",
                        f"Win 2: {sorted_trades[i-1].symbol} +${sorted_trades[i-1].pnl:.2f}",
                        f"Next: {sorted_trades[i].symbol} {sorted_trades[i].quantity}x size"
                    ],
                    severity="high",
                    description="Increasing position size significantly after consecutive wins. Overconfidence from recent success.",
                    mitigation="Fixed position sizing rules. Mandatory cooldown after 2 consecutive wins. Reduce size after wins."
                ))
                break
        
        # 3. Loss Aversion - cutting winners too small
        if winners:
            avg_win = statistics.mean([t.pnl for t in winners])
            max_win = max(t.pnl for t in winners)
            if max_win > avg_win * 5:  # Some wins much larger than average
                small_wins = [w for w in winners if w.pnl < avg_win * 0.5]
                if len(small_wins) > len(winners) * 0.4:
                    biases.append(BiasAssessment(
                        bias_name="Loss Aversion / Premature Profit Taking",
                        detected=True,
                        confidence=0.7,
                        evidence=[
                            f"{len(small_wins)}/{len(winners)} wins below 50% of avg win",
                            f"Avg win: ${statistics.mean([w.pnl for w in winners]):.2f}",
                            f"Max win: ${max_win:.2f}",
                            f"Small wins: {len(small_wins)}"
                        ],
                        severity="medium",
                        description="Taking many small profits while allowing some winners to run much larger. Fear of giving back profits.",
                        mitigation="Use trailing stops instead of fixed targets. Scale out: take partial at 1R, let rest run. Minimum hold time for winners."
                    ))
                else:
                    biases.append(BiasAssessment(
                        bias_name="Loss Aversion",
                        detected=False,
                        confidence=0.4,
                        evidence=[],
                        severity="low",
                        description="Profit-taking behavior appears balanced.",
                        mitigation="Continue monitoring."
                    ))
        
        # 4. Recency Bias - overweighting recent trades
        # Check if recent trades have disproportionate influence on sizing
        recent_trades = sorted(trades, key=lambda t: t.entry_time or datetime.now())[-10:]
        if len(recent_trades) >= 5:
            recent_avg_qty = statistics.mean([t.quantity for t in recent_trades])
            all_avg_qty = statistics.mean([t.quantity for t in trades])
            
            if recent_avg_qty > all_avg_qty * 1.5:
                biases.append(BiasAssessment(
                    bias_name="Recency Bias",
                    detected=True,
                    confidence=0.6,
                    evidence=[
                        f"Recent 10 trades avg size: {recent_avg_qty:.1f}",
                        f"All trades avg size: {all_avg_qty:.1f}",
                        f"Increase: {recent_avg_qty/all_avg_qty:.1f}x"
                    ],
                    severity="medium",
                    description="Recent trades have disproportionately larger position sizes. Recent experience overweighted.",
                    mitigation="Fixed position sizing rules. Weekly review of sizing rules. Don't adjust size based on recent PnL."
                ))
        
        # 5. Confirmation Bias - only trading one direction
        longs = [t for t in trades if t.side == 'buy']
        shorts = [t for t in trades if t.side == 'sell']
        
        if len(trades) > 10:
            if len(longs) > len(trades) * 0.9:
                biases.append(BiasAssessment(
                    bias_name="Confirmation Bias - Directional",
                    detected=True,
                    confidence=0.8,
                    evidence=[
                        f"Longs: {len(longs)} ({len(longs)/len(trades)*100:.1f}%)",
                        f"Shorts: {len(shorts)} ({len(shorts)/len(trades)*100:.1f}%)"
                    ],
                    severity="medium",
                    description="Overwhelmingly trading one direction. May be missing opportunities or confirming bias.",
                    mitigation="Force yourself to consider both sides. Set minimum % for counter-trend trades. Review bearish setups weekly."
                ))
            elif len(shorts) > len(trades) * 0.9:
                biases.append(BiasAssessment(
                    bias_name="Confirmation Bias - Directional",
                    detected=True,
                    confidence=0.8,
                    evidence=[
                        f"Shorts: {len(shorts)} ({len(shorts)/len(trades)*100:.1f}%)",
                        f"Longs: {len(longs)} ({len(longs)/len(trades)*100:.1f}%)"
                    ],
                    severity="medium",
                    description="Overwhelmingly trading short side. May be missing long opportunities.",
                    mitigation="Force yourself to consider long setups. Set minimum % for long trades. Review bullish setups weekly."
                ))
        
        # 6. Gambler's Fallacy - expecting reversal after streak
        # Check for counter-trend trades after strong trends
        # Simplified - would need market data
        
        return biases
    
    def _analyze_emotional_states(self, trades: List) -> List[EmotionalState]:
        """Analyze emotional states during trading."""
        states = []
        
        # Fear - small position sizes, quick exits
        fear_trades = [t for t in trades if t.quantity < 10 and t.pnl is not None]
        if fear_trades:
            fear_pnl = statistics.mean([t.pnl for t in fear_trades])
            states.append(EmotionalState(
                state_name="Fear/Caution",
                frequency=len(fear_trades) / len(trades) * 100,
                avg_pnl=fear_pnl,
                description="Small position sizes suggest fear of loss or lack of conviction",
                triggers=["Recent losses", "High volatility", "Uncertain setups"]
            ))
        
        # Greed - oversized positions, holding too long
        greedy_trades = [t for t in trades if t.quantity > 1000]
        if greedy_trades:
            greed_pnl = statistics.mean([t.pnl for t in greedy_trades if t.pnl is not None])
            states.append(EmotionalState(
                state_name="Greed/Aggression",
                frequency=len(greedy_trades) / len(trades) * 100,
                avg_pnl=greed_pnl,
                description="Oversized positions suggesting greed or overconfidence",
                triggers=["Recent wins", "Strong conviction", "FOMO"]
            ))
        
        # Frustration - revenge trading patterns
        frustration_count = 0
        for i in range(1, len(trades)):
            prev = trades[i-1]
            curr = trades[i]
            if prev.pnl < 0 and curr.quantity > prev.quantity * 1.5:
                frustration_count += 1
                
        if frustration_count > 0:
            frustration_trades = [t for t in trades if any(
                t.trade_id == trades[i].trade_id and trades[i-1].pnl < 0 and t.quantity > trades[i-1].quantity * 1.5
                for i in range(1, len(trades))
            )]
            frustration_pnl = statistics.mean([t.pnl for t in frustration_trades if t.pnl is not None]) if frustration_trades else 0
            states.append(EmotionalState(
                state_name="Frustration/Revenge",
                frequency=frustration_count / len(trades) * 100,
                avg_pnl=frustration_pnl,
                description="Increasing size immediately after losses - emotional reaction to losses",
                triggers=["Consecutive losses", "Large single loss", "Missed stops"]
            ))
        
        # Euphoria - oversized after wins
        euphoria_count = 0
        for i in range(2, len(trades)):
            if trades[i-2].pnl > 0 and trades[i-1].pnl > 0 and trades[i].quantity > trades[i-1].quantity * 1.5:
                euphoria_count += 1
                
        if euphoria_count > 0:
            euphoria_trades = [trades[i] for i in range(2, len(trades)) 
                              if trades[i-2].pnl > 0 and trades[i-1].pnl > 0 
                              and trades[i].quantity > trades[i-1].quantity * 1.5]
            euphoria_pnl = statistics.mean([t.pnl for t in euphoria_trades if t.pnl is not None]) if euphoria_trades else 0
            states.append(EmotionalState(
                state_name="Euphoria/Overconfidence",
                frequency=euphoria_count / len(trades) * 100,
                avg_pnl=euphoria_pnl,
                description="Increasing size after consecutive wins - riding the high",
                triggers=["Win streaks", "Large wins", "Market euphoria"]
            ))
        
        # Discipline - consistent sizing, following rules
        disciplined_trades = [t for t in trades if t.quantity > 0]
        if disciplined_trades:
            quantities = [t.quantity for t in disciplined_trades]
            cv = statistics.stdev(quantities) / statistics.mean(quantities) if statistics.mean(quantities) > 0 else 1
            if cv < 0.2:  # Low coefficient of variation = consistent
                states.append(EmotionalState(
                    state_name="Discipline/Consistency",
                    frequency=len(disciplined_trades) / len(trades) * 100,
                    avg_pnl=statistics.mean([t.pnl for t in disciplined_trades if t.pnl is not None]),
                    description="Consistent position sizing suggests disciplined, rule-based trading",
                    triggers=["Following plan", "Emotional control", "Risk rules"]
                ))
        
        return states
    
    def _profile_personality(self, trades: List) -> List[PersonalityProfile]:
        """Profile trader personality traits."""
        traits = []
        
        # Risk Tolerance
        if trades:
            position_sizes = [t.quantity for t in trades]
            avg_size = statistics.mean(position_sizes)
            max_size = max(position_sizes)
            
            if max_size > avg_size * 5:
                traits.append(PersonalityProfile(
                    trait="Risk Tolerance",
                    score=85,
                    description="High risk tolerance - takes very large positions relative to average",
                    trading_implications=[
                        "Potential for large gains but also large drawdowns",
                        "May struggle with risk management during drawdowns",
                        "Needs strict position limits"
                    ]
                ))
            elif max_size < avg_size * 1.5:
                traits.append(PersonalityProfile(
                    trait="Risk Tolerance",
                    score=30,
                    description="Low risk tolerance - very consistent, small position sizes",
                    trading_implications=[
                        "Consistent but limited upside",
                        "May miss opportunities due to fear",
                        "Good risk control but may underperform in trending markets"
                    ]
                ))
            else:
                traits.append(PersonalityProfile(
                    trait="Risk Tolerance",
                    score=55,
                    description="Moderate risk tolerance - balanced position sizing",
                    trading_implications=[
                        "Balanced approach to risk and reward",
                        "Good baseline for consistent growth",
                        "Can scale up with proven strategies"
                    ]
                ))
        
        # Impulsivity
        if trades:
            quick_trades = [t for t in trades if t.exit_time and t.entry_time 
                           and (t.exit_time - t.entry_time).total_seconds() < 300]
            impulsivity_score = min(100, len(quick_trades) / len(trades) * 200)
            
            traits.append(PersonalityProfile(
                trait="Impulsivity",
                score=impulsivity_score,
                description="High" if impulsivity_score > 60 else "Low" if impulsivity_score < 30 else "Moderate",
                trading_implications=[
                    "High: Tends to react quickly, may overtrade, struggle with patience",
                    "Low: May miss fast moves, but better at waiting for setups"
                ][:1 if impulsivity_score > 50 else 1]
            ))
        
        # Discipline
        if trades:
            # Check for consistent rule following
            tagged_trades = [t for t in trades if t.strategy]
            discipline_score = len(tagged_trades) / len(trades) * 100
            
            traits.append(PersonalityProfile(
                trait="Discipline/Rule Following",
                score=discipline_score,
                description="High" if discipline_score > 70 else "Low" if discipline_score < 40 else "Moderate",
                trading_implications=[
                    "High: Follows trading plan, tags strategies, reviews performance",
                    "Low: Ad-hoc decisions, hard to analyze and improve"
                ][:1 if discipline_score > 50 else 1]
            ))
        
        # Analytical vs Intuitive
        if trades:
            tagged = [t for t in trades if t.notes and len(t.notes) > 20]
            analytical_score = min(100, len(tagged) / len(trades) * 200)
            
            traits.append(PersonalityProfile(
                trait="Decision Style",
                score=analytical_score,
                description="Analytical" if analytical_score > 60 else "Intuitive" if analytical_score < 30 else "Balanced",
                trading_implications=[
                    "Analytical: Data-driven, journals extensively, systematic approach",
                    "Intuitive: Pattern recognition, gut feel, faster decisions"
                ][:1 if analytical_score > 50 else 1]
            ))
        
        # Patience
        if trades:
            long_holds = [t for t in trades if t.exit_time and t.entry_time 
                         and (t.exit_time - t.entry_time).total_seconds() > 3600]
            patience_score = min(100, len(long_holds) / len(trades) * 150)
            
            traits.append(PersonalityProfile(
                trait="Patience",
                score=patience_score,
                description="High" if patience_score > 60 else "Low" if patience_score < 30 else "Moderate",
                trading_implications=[
                    "High: Willing to wait for setups, holds winners, fewer trades",
                    "Low: Needs action, overtrades, cuts winners short"
                ][:1 if patience_score > 50 else 1]
            ))
        
        return traits
    
    def _assess_risk_profile(self, trades: List) -> Dict[str, Any]:
        """Assess overall risk profile."""
        if not trades:
            return {}
            
        pnls = [t.pnl for t in trades if t.pnl is not None]
        if not pnls:
            return {}
            
        total_pnl = sum(pnls)
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        
        max_win = max(pnls) if pnls else 0
        max_loss = min(pnls) if pnls else 0
        
        # Equity curve for drawdown
        equity = 0
        peak = 0
        max_dd = 0
        for pnl in pnls:
            equity += pnl
            if equity > peak:
                peak = equity
            dd = peak - equity
            if dd > max_dd:
                max_dd = dd
        
        return {
            "total_pnl": total_pnl,
            "avg_pnl_per_trade": statistics.mean(pnls),
            "win_rate": len(wins) / len(pnls) * 100,
            "avg_win": statistics.mean(wins) if wins else 0,
            "avg_loss": statistics.mean(losses) if losses else 0,
            "max_win": max_win,
            "max_loss": max_loss,
            "max_drawdown": max_dd,
            "profit_factor": sum(wins) / abs(sum(losses)) if losses else float('inf'),
            "expectancy": (len(wins)/len(pnls) * statistics.mean(wins) if wins else 0) + 
                         (len(losses)/len(pnls) * statistics.mean(losses) if losses else 0),
            "risk_of_ruin_estimate": self._estimate_risk_of_ruin(wins, losses),
            "kelly_fraction": self._kelly_fraction(wins, losses),
        }
    
    def _estimate_risk_of_ruin(self, wins: List[float], losses: List[float]) -> float:
        """Estimate risk of ruin (simplified)."""
        if not wins or not losses:
            return 0.0
            
        win_rate = len(wins) / (len(wins) + len(losses))
        avg_win = statistics.mean(wins)
        avg_loss = abs(statistics.mean(losses))
        
        if avg_loss == 0:
            return 0.0
            
        # Simplified risk of ruin formula
        payoff_ratio = avg_win / avg_loss
        if payoff_ratio <= 0:
            return 1.0
            
        ror = ((1 - win_rate) / win_rate) ** (1 / payoff_ratio) if win_rate > 0 else 1.0
        return min(1.0, max(0.0, ror))
    
    def _kelly_fraction(self, wins: List[float], losses: List[float]) -> float:
        """Calculate Kelly criterion fraction."""
        if not wins or not losses:
            return 0.0
            
        win_rate = len(wins) / (len(wins) + len(losses))
        avg_win = statistics.mean(wins)
        avg_loss = abs(statistics.mean(losses))
        
        if avg_loss == 0:
            return 0.0
            
        win_loss_ratio = avg_win / avg_loss
        kelly = (win_rate * win_loss_ratio - (1 - win_rate)) / win_loss_ratio
        return max(0.0, min(1.0, kelly))
    
    def _generate_recommendations(self, biases, emotional_states, personality_traits, risk_profile) -> List[str]:
        """Generate actionable recommendations."""
        recs = []
        
        # From biases
        high_biases = [b for b in biases if b.detected and b.severity in ['high', 'critical']]
        for b in high_biases:
            recs.append(f"[{b.bias_name}] {b.mitigation}")
            
        # From emotional states
        for state in emotional_states:
            if state.frequency > 20 and state.avg_pnl < 0:
                recs.append(f"[{state.state_name}] Address this emotional state - occurs {state.frequency:.1f}% of trades with negative expectancy")
                
        # From personality
        for trait in personality_traits:
            if trait.score > 80 and trait.trait in ["Risk Tolerance", "Impulsivity"]:
                recs.append(f"[{trait.trait}] High {trait.trait} - implement strict position limits and mandatory cooldowns")
            elif trait.score < 30 and trait.trait in ["Risk Tolerance", "Patience"]:
                recs.append(f"[{trait.trait}] Low {trait.trait} - work on building confidence with smaller, consistent wins")
                
        # From risk profile
        if risk_profile.get("max_drawdown", 0) > 10000:
            recs.append(f"[Risk] Max drawdown ${risk_profile['max_drawdown']:.0f} - reduce position sizes or add daily loss limits")
            
        if risk_profile.get("risk_of_ruin_estimate", 0) > 0.1:
            recs.append(f"[Risk] Risk of ruin estimate: {risk_profile['risk_of_ruin_estimate']:.1%} - reduce leverage immediately")
            
        if risk_profile.get("kelly_fraction", 0) < 0.05:
            recs.append(f"[Risk] Kelly fraction very low ({risk_profile['kelly_fraction']:.1%}) - strategy may have negative expectancy")
            
        # General
        recs.append("Journal every trade with emotional state tags (fear/greed/confidence/frustration)")
        recs.append("Weekly review: compare behavior patterns vs. rules")
        recs.append("Monthly: calculate Kelly fraction, adjust position sizing")
        recs.append("Quarterly: full psychological profile review")
        
        return recs
    
    def _generate_summary(self, biases, emotional_states, personality_traits, risk_profile) -> str:
        """Generate executive summary."""
        high_biases = len([b for b in biases if b.detected and b.severity in ['high', 'critical']])
        neg_states = len([s for s in emotional_states if s.avg_pnl < 0 and s.frequency > 15])
        
        summary = f"""
Psychological Profile Summary:
==============================
Total Trades Analyzed: {risk_profile.get('total_trades', 'N/A')}

Key Findings:
- High-severity biases detected: {high_biases}
- Negative emotional states: {neg_states}
- Risk of Ruin: {risk_profile.get('risk_of_ruin_estimate', 0):.1%}
- Kelly Fraction: {risk_profile.get('kelly_fraction', 0):.1%}

Dominant Traits:
"""
        for trait in sorted(personality_traits, key=lambda x: x.score, reverse=True)[:3]:
            summary += f"  - {trait.trait}: {trait.score:.0f}/100 ({trait.description.split(' - ')[0]})\n"
            
        summary += "\nTop Recommendations:\n"
        for i, rec in enumerate(self._generate_recommendations(biases, emotional_states, personality_traits, risk_profile)[:3], 1):
            summary += f"  {i}. {rec}\n"
            
        return summary


async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Psychology Profiler')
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
    
    profiler = PsychologyProfiler(trades)
    report = profiler.analyze()
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(asdict(report), f, indent=2, default=str)
        print(f"Results saved to {args.output}")
    else:
        print(json.dumps(asdict(report), indent=2, default=str))


if __name__ == '__main__':
    asyncio.run(main())