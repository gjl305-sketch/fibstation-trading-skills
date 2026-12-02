#!/usr/bin/env python3
"""
Journal Generator - AI-powered trading journal entries.
Generates structured journal entries from trade data with AI insights.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from collections import defaultdict
from pathlib import Path
import statistics

from scripts.trade_importer import Trade, TradeImporter
from scripts.performance_analyzer import PerformanceAnalyzer
from scripts.behavior_analyzer import BehaviorAnalyzer
from scripts.psychology_profiler import PsychologyProfiler


@dataclass
class JournalEntry:
    """A single journal entry."""
    date: str
    trade_id: str
    symbol: str
    side: str
    quantity: float
    entry_price: float
    exit_price: Optional[float]
    pnl: Optional[float]
    pnl_pct: Optional[float]
    hold_time_hours: Optional[float]
    strategy: str
    tags: List[str]
    pre_market_notes: str
    during_trade_notes: str
    post_trade_notes: str
    emotional_state: str
    lessons_learned: str
    what_went_well: str
    what_to_improve: str
    ai_insights: str
    rating: int  # 1-5


class JournalGenerator:
    """Generate AI-powered trading journal entries."""
    
    def __init__(self, trades: List = None):
        self.trades = trades or []
        self.performance_analyzer = PerformanceAnalyzer()
        self.behavior_analyzer = BehaviorAnalyzer()
        self.psychology_profiler = PsychologyProfiler()
        
    def load_trades(self, trades: List):
        """Load trades for journal generation."""
        self.trades = trades
        self.performance_analyzer.load_trades(trades)
        self.behavior_analyzer.load_trades(trades)
        self.psychology_profiler.load_trades(trades)
        
    def generate_entries(self, include_ai: bool = True) -> List[JournalEntry]:
        """Generate journal entries for all trades."""
        entries = []
        
        # Run analyses
        self.performance_analyzer.analyze()
        self.behavior_analyzer.analyze()
        psychology_report = self.psychology_profiler.analyze()
        
        # Group trades by date
        by_date = defaultdict(list)
        for trade in self.trades:
            if trade.entry_time:
                date_key = trade.entry_time.date().isoformat()
                by_date[date_key].append(trade)
                
        for date_str, day_trades in sorted(by_date.items()):
            for trade in day_trades:
                entry = self._generate_entry(trade, day_trades, psychology_report, include_ai)
                entries.append(entry)
                
        return entries
    
    def _generate_entry(self, trade, day_trades, psychology_report, include_ai) -> JournalEntry:
        """Generate a single journal entry."""
        # Calculate hold time
        hold_time = None
        if trade.exit_time and trade.entry_time:
            hold_time = (trade.exit_time - trade.entry_time).total_seconds() / 3600
            
        # Pre-market notes (from tags, strategy, etc.)
        pre_market = self._generate_pre_market_notes(trade)
        
        # During trade notes
        during = self._generate_during_trade_notes(trade)
        
        # Post-trade notes
        post = self._generate_post_trade_notes(trade)
        
        # Emotional state
        emotional = self._infer_emotional_state(trade)
        
        # AI insights
        ai_insights = ""
        if include_ai:
            ai_insights = self._generate_ai_insights(trade)
            
        # Lessons
        lessons = self._generate_lessons(trade)
        
        # Rating
        rating = self._rate_trade(trade)
        
        return JournalEntry(
            date=trade.entry_time.date().isoformat() if trade.entry_time else datetime.now().date().isoformat(),
            trade_id=trade.trade_id,
            symbol=trade.symbol,
            side=trade.side,
            quantity=trade.quantity,
            entry_price=trade.entry_price,
            exit_price=trade.exit_price,
            pnl=trade.pnl,
            pnl_pct=trade.pnl_pct,
            hold_time_hours=hold_time,
            strategy=trade.strategy or "untagged",
            tags=trade.tags,
            pre_market_notes=pre_market,
            during_trade_notes=during,
            post_trade_notes=post,
            emotional_state=emotional,
            lessons_learned=lessons,
            what_went_well=self._what_went_well(trade),
            what_to_improve=self._what_to_improve(trade),
            ai_insights=ai_insights,
            rating=rating
        )
    
    def _generate_pre_market_notes(self, trade) -> str:
        """Generate pre-market analysis notes."""
        notes = []
        
        if trade.strategy:
            notes.append(f"Strategy: {trade.strategy}")
            
        if trade.tags:
            notes.append(f"Tags: {', '.join(trade.tags)}")
            
        # Context from time of day
        if trade.entry_time:
            hour = trade.entry_time.hour
            if hour < 10:
                notes.append("Pre-market / early session entry")
            elif hour < 12:
                notes.append("Morning session entry")
            elif hour < 15:
                notes.append("Mid-day entry")
            else:
                notes.append("Late session / EOD entry")
                
        # Position size context
        if trade.quantity > 1000:
            notes.append(f"Large position: {trade.quantity} shares")
        elif trade.quantity < 100:
            notes.append(f"Small position: {trade.quantity} shares")
            
        return "\n".join(notes) if notes else "Standard setup per rules."
    
    def _generate_during_trade_notes(self, trade) -> str:
        """Generate during-trade notes."""
        notes = []
        
        if trade.exit_time and trade.entry_time:
            hold_min = (trade.exit_time - trade.entry_time).total_seconds() / 60
            if hold_min < 5:
                notes.append("Very quick exit (< 5 min)")
            elif hold_min < 30:
                notes.append(f"Quick exit ({hold_min:.0f} min)")
            elif hold_min < 60:
                notes.append(f"Short hold ({hold_min:.0f} min)")
            elif hold_min < 240:
                notes.append(f"Standard hold ({hold_min:.0f} min)")
            else:
                notes.append(f"Extended hold ({hold_min/60:.1f} hours)")
                
        if trade.pnl is not None:
            if trade.pnl > 0:
                notes.append(f"Winner: +${trade.pnl:.2f}")
            elif trade.pnl < 0:
                notes.append(f"Loser: ${trade.pnl:.2f}")
            else:
                notes.append("Breakeven")
                
        if trade.tags:
            notes.append(f"Tags: {', '.join(trade.tags)}")
            
        return "\n".join(notes) if notes else "Trade executed per plan."
    
    def _generate_post_trade_notes(self, trade) -> str:
        """Generate post-trade analysis notes."""
        notes = []
        
        if trade.pnl is not None:
            if trade.pnl > 0:
                notes.append(f"✓ Profitable: +${trade.pnl:.2f} ({trade.pnl_pct:.1f}%)")
            elif trade.pnl < 0:
                notes.append(f"✗ Loss: ${trade.pnl:.2f} ({trade.pnl_pct:.1f}%)")
            else:
                notes.append("○ Breakeven")
                
        # Check for rule adherence
        if trade.quantity > 5000:
            notes.append("⚠ Large position size - review sizing rules")
            
        if trade.hold_time_hours and trade.hold_time_hours > 4:
            notes.append("⚠ Extended hold - consider if plan was followed")
            
        if not trade.strategy:
            notes.append("⚠ No strategy tagged - add for tracking")
            
        if not trade.tags:
            notes.append("⚠ No tags - add context for future review")
            
        return "\n".join(notes) if notes else "Trade completed per plan."
    
    def _infer_emotional_state(self, trade) -> str:
        """Infer emotional state from trade characteristics."""
        if trade.pnl is None:
            return "unknown"
            
        if trade.pnl > 0:
            if trade.exit_time and trade.entry_time:
                hold = (trade.exit_time - trade.entry_time).total_seconds() / 60
                if hold < 10:
                    return "anxious/quick profit taking"
                elif hold > 120:
                    return "confident/patient"
            return "satisfied"
        else:
            if trade.exit_time and trade.entry_time:
                hold = (trade.exit_time - trade.entry_time).total_seconds() / 60
                if hold > 120:
                    return "hopeful/stubborn (holding loser)"
                elif hold < 10:
                    return "disciplined/quick stop"
            return "disappointed/frustrated"
    
    def _generate_ai_insights(self, trade) -> str:
        """Generate AI-powered insights for the trade."""
        insights = []
        
        # Performance context
        if trade.pnl is not None:
            if trade.pnl > 0:
                insights.append(f"✓ Profitable trade (+${trade.pnl:.2f}). ")
            else:
                insights.append(f"✗ Loss (${trade.pnl:.2f}). ")
                
        # Pattern matching
        if trade.quantity > 1000:
            insights.append("Large position size - ensure risk is within limits. ")
            
        if trade.hold_time_hours and trade.hold_time_hours < 0.1:
            insights.append("Very short hold - consider if this matches your strategy or indicates hesitation. ")
            
        if trade.hold_time_hours and trade.hold_time_hours > 4 and trade.pnl and trade.pnl < 0:
            insights.append("Holding a loser for extended period - review stop-loss discipline. ")
            
        # Strategy alignment
        if trade.strategy:
            insights.append(f"Tagged as '{trade.strategy}' - track this strategy's performance separately. ")
        else:
            insights.append("No strategy tag - add for better attribution analysis. ")
            
        return "".join(insights) if insights else "Trade aligns with standard patterns."
    
    def _generate_lessons(self, trade) -> str:
        """Generate lessons learned."""
        lessons = []
        
        if trade.pnl is not None:
            if trade.pnl > 0:
                lessons.append("Profit taken - confirm if exit rules were followed or if more was available.")
            else:
                lessons.append("Loss taken - verify stop-loss was honored and position size was appropriate.")
                
        if trade.hold_time_hours and trade.hold_time_hours < 0.1:
            lessons.append("Very short hold - evaluate if this is strategy or emotion-driven.")
            
        if trade.quantity > 1000:
            lessons.append("Large size - confirm risk per trade is within 1-2% of equity.")
            
        if not trade.strategy:
            lessons.append("Always tag strategy for performance attribution.")
            
        return "\n".join(lessons) if lessons else "Trade followed plan."
    
    def _what_went_well(self, trade) -> str:
        """What went well with this trade."""
        items = []
        
        if trade.pnl is not None and trade.pnl > 0:
            items.append("Profitable outcome")
            
        if trade.exit_time and trade.entry_time:
            hold = (trade.exit_time - trade.entry_time).total_seconds() / 60
            if 30 <= hold <= 240:
                items.append("Good hold time - not too quick, not too long")
                
        if trade.quantity < 500:
            items.append("Conservative position sizing")
            
        if trade.strategy:
            items.append(f"Strategy '{trade.strategy}' tagged")
            
        if trade.tags:
            items.append(f"Context tagged: {', '.join(trade.tags)}")
            
        return "\n".join(items) if items else "Executed per plan"
    
    def _what_to_improve(self, trade) -> str:
        """What to improve for next time."""
        items = []
        
        if trade.pnl is not None and trade.pnl < 0:
            items.append("Loss - review if stop was optimal or if entry could be improved")
            
        if trade.hold_time_hours and trade.hold_time_hours < 0.1:
            items.append("Very short hold - check for overtrading or hesitation")
            
        if trade.hold_time_hours and trade.hold_time_hours > 4 and trade.pnl and trade.pnl < 0:
            items.append("Long hold on loser - tighten stop-loss discipline")
            
        if trade.quantity > 2000:
            items.append("Large size - verify risk % is within limits")
            
        if not trade.strategy:
            items.append("Add strategy tag for tracking")
            
        if not trade.tags:
            items.append("Add contextual tags (setup type, market condition, etc.)")
            
        if not trade.notes:
            items.append("Add trade notes for future reference")
            
        return "\n".join(items) if items else "No significant improvements identified"
    
    def _rate_trade(self, trade) -> int:
        """Rate trade 1-5."""
        score = 3  # baseline
        
        if trade.pnl is not None:
            if trade.pnl > 0:
                score += 1
            else:
                score -= 1
                
        if trade.strategy:
            score += 1
            
        if trade.tags:
            score += 1
            
        if trade.hold_time_hours and 0.5 <= trade.hold_time_hours <= 4:
            score += 1
        elif trade.hold_time_hours and trade.hold_time_hours < 0.1:
            score -= 1
            
        return max(1, min(5, score))
    
    def export_markdown(self, entries: List[JournalEntry], output_path: str):
        """Export journal as markdown."""
        with open(output_path, 'w') as f:
            f.write("# Trading Journal\n\n")
            
            current_date = None
            for entry in entries:
                if entry.date != current_date:
                    current_date = entry.date
                    f.write(f"## {current_date}\n\n")
                    
                f.write(f"### {entry.symbol} {entry.side.upper()} {entry.quantity} @ {entry.entry_price}\n")
                f.write(f"- **Trade ID:** {entry.trade_id}\n")
                f.write(f"- **Entry:** {entry.entry_price} | **Exit:** {entry.exit_price or 'OPEN'}\n")
                f.write(f"- **PnL:** ${entry.pnl:.2f} ({entry.pnl_pct:.1f}%)\n" if entry.pnl is not None else "- **PnL:** OPEN\n")
                f.write(f"- **Hold:** {entry.hold_time_hours:.1f}h\n" if entry.hold_time_hours else "- **Hold:** OPEN\n")
                f.write(f"- **Strategy:** {entry.strategy}\n")
                f.write(f"- **Tags:** {', '.join(entry.tags)}\n")
                f.write(f"- **Rating:** {'⭐' * entry.rating}\n\n")
                
                f.write("**Pre-Market:**\n")
                f.write(f"{entry.pre_market_notes}\n\n")
                
                f.write("**During Trade:**\n")
                f.write(f"{entry.during_trade_notes}\n\n")
                
                f.write("**Post-Trade:**\n")
                f.write(f"{entry.post_trade_notes}\n\n")
                
                f.write(f"**Emotional State:** {entry.emotional_state}\n\n")
                
                f.write("**What Went Well:**\n")
                f.write(f"{entry.what_went_well}\n\n")
                
                f.write("**What to Improve:**\n")
                f.write(f"{entry.what_to_improve}\n\n")
                
                f.write("**Lessons Learned:**\n")
                f.write(f"{entry.lessons_learned}\n\n")
                
                if entry.ai_insights:
                    f.write("**AI Insights:**\n")
                    f.write(f"{entry.ai_insights}\n\n")
                    
                f.write("---\n\n")
                
    def export_json(self, entries: List[JournalEntry], output_path: str):
        """Export journal as JSON."""
        data = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_entries": len(entries),
            "entries": [asdict(e) for e in entries]
        }
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
            
    def export_html(self, entries: List[JournalEntry], output_path: str):
        """Export journal as HTML with styling."""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Trading Journal</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; background: #0d1117; color: #c9d1d9; }
        h1 { color: #58a6ff; border-bottom: 1px solid #30363d; padding-bottom: 10px; }
        h2 { color: #58a6ff; margin-top: 40px; }
        h3 { color: #7ee787; }
        .trade { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; margin: 20px 0; }
        .trade-header { display: flex; justify-content: space-between; margin-bottom: 15px; }
        .trade-meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 15px; }
        .meta-item { background: #0d1117; padding: 10px; border-radius: 4px; }
        .meta-label { font-size: 12px; color: #8b949e; }
        .meta-value { font-weight: bold; font-size: 16px; }
        .profit { color: #3fb950; } .loss { color: #f85149; }
        .section { margin: 15px 0; }
        .section-title { font-weight: bold; color: #58a6ff; margin-bottom: 5px; }
        .rating { color: #d29922; font-size: 24px; }
        .tags { display: flex; gap: 5px; flex-wrap: wrap; }
        .tag { background: #21262d; padding: 2px 8px; border-radius: 3px; font-size: 12px; }
    </style>
</head>
<body>
    <h1>📓 Trading Journal</h1>
"""
        
        current_date = None
        for entry in entries:
            if entry.date != current_date:
                current_date = entry.date
                html += f"<h2>{current_date}</h2>\n"
                
            pnl_class = "profit" if entry.pnl and entry.pnl > 0 else "loss" if entry.pnl and entry.pnl < 0 else ""
            
            html += f"""
    <div class="trade">
        <div class="trade-header">
            <h3>{entry.symbol} {entry.side.upper()} {entry.quantity} shares</h3>
            <div class="rating">{'⭐' * entry.rating}</div>
        </div>
        <div class="trade-meta">
            <div class="meta-item">
                <div class="meta-label">Entry / Exit</div>
                <div class="meta-value">{entry.entry_price} → {entry.exit_price or 'OPEN'}</div>
            </div>
            <div class="meta-item">
                <div class="meta-label">PnL</div>
                <div class="meta-value {pnl_class}">${entry.pnl:.2f} ({entry.pnl_pct:.1f}%)</div>""" if entry.pnl is not None else """
            <div class="meta-item">
                <div class="meta-label">PnL</div>
                <div class="meta-value">OPEN</div>"""
            html += f"""
            </div>
            <div class="meta-item">
                <div class="meta-label">Hold Time</div>
                <div class="meta-value">{entry.hold_time_hours:.1f}h</div>""" if entry.hold_time_hours else """
            <div class="meta-item">
                <div class="meta-label">Hold Time</div>
                <div class="meta-value">OPEN</div>"""
            html += f"""
            </div>
            <div class="meta-item">
                <div class="meta-label">Strategy</div>
                <div class="meta-value">{entry.strategy}</div>
            </div>
        </div>
        <div class="tags">""" + "".join(f'<span class="tag">{tag}</span>' for tag in entry.tags) + """</div>
        
        <div class="section">
            <div class="section-title">📋 Pre-Market</div>
            <div>""" + entry.pre_market_notes.replace('\n', '<br>') + """</div>
        </div>
        <div class="section">
            <div class="section-title">⚡ During Trade</div>
            <div>""" + entry.during_trade_notes.replace('\n', '<br>') + """</div>
        </div>
        <div class="section">
            <div class="section-title">📝 Post-Trade</div>
            <div>""" + entry.post_trade_notes.replace('\n', '<br>') + """</div>
        </div>
        <div class="section">
            <div class="section-title">😌 Emotional State</div>
            <div>""" + entry.emotional_state + """</div>
        </div>
        <div class="section">
            <div class="section-title">✅ What Went Well</div>
            <div>""" + entry.what_went_well.replace('\n', '<br>') + """</div>
        </div>
        <div class="section">
            <div class="section-title">🔧 What to Improve</div>
            <div>""" + entry.what_to_improve.replace('\n', '<br>') + """</div>
        </div>
        <div class="section">
            <div class="section-title">💡 Lessons Learned</div>
            <div>""" + entry.lessons_learned.replace('\n', '<br>') + """</div>
        </div>
        <div class="section">
            <div class="section-title">🤖 AI Insights</div>
            <div>""" + entry.ai_insights.replace('\n', '<br>') + """</div>
        </div>
    </div>
"""
        
        html += "</body></html>"
        
        with open(output_path, 'w') as f:
            f.write(html)


async def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Journal Generator')
    parser.add_argument('--source', choices=['alpaca', 'moomoo', 'tradier', 'csv', 'json'], required=True)
    parser.add_argument('--input', required=True, help='Input file')
    parser.add_argument('--output', help='Output file')
    parser.add_argument('--format', choices=['json', 'md', 'html'], default='json')
    parser.add_argument('--no-ai', action='store_true', help='Skip AI insights')
    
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
    
    generator = JournalGenerator(trades)
    entries = generator.generate_entries(include_ai=not args.no_ai)
    
    if args.output:
        if args.format == 'json':
            generator.export_json(entries, args.output)
        elif args.format == 'md':
            generator.export_markdown(entries, args.output)
        elif args.format == 'html':
            generator.export_html(entries, args.output)
        print(f"Journal exported to {args.output}")
    else:
        print(json.dumps([asdict(e) for e in entries], indent=2, default=str))


if __name__ == '__main__':
    asyncio.run(main())