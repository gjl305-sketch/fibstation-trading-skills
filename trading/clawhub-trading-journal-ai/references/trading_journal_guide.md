# Trading Journal AI - Reference Guide

## Overview
The Trading Journal AI skill provides a comprehensive suite of tools for automated trade journaling, performance analysis, behavioral pattern detection, psychological profiling, and risk management.

## Components

### 1. Trade Importer (`trade_importer.py`)
Imports trades from multiple broker formats:
- **Alpaca**: Activities API (fills, orders)
- **Moomoo**: Order updates from OpenD
- **Tradier**: Order history
- **CSV**: Custom column mapping
- **JSON**: Native trade format

**Usage:**
```bash
python scripts/trade_importer.py --source alpaca --input activities.json --output trades.json
python scripts/trade_importer.py --source csv --input trades.csv --output trades.json
```

### 2. Performance Analyzer (`performance_analyzer.py`)
Comprehensive performance metrics:
- Win rate, profit factor, expectancy
- Sharpe/Sortino ratios
- Max drawdown, max runup
- Streak analysis
- Hold time analysis
- Period PnL (daily/monthly)
- R-multiples and expectancy in R
- By symbol, strategy, time of day

**Usage:**
```bash
python scripts/performance_analyzer.py --source json --input trades.json --output performance.json
```

### 3. Behavior Analyzer (`behavior_analyzer.py`)
Detects behavioral patterns and biases:
- Revenge trading
- Overtrading
- Hesitation / cutting winners short
- FOMO entries
- Holding losers too long
- Position sizing inconsistency
- Time-of-day bias
- Symbol obsession
- Strategy drift
- Risk creep
- Martingale behavior
- Overconfidence after wins

**Usage:**
```bash
python scripts/behavior_analyzer.py --source json --input trades.json --output behavior.json
```

### 4. Psychology Profiler (`psychology_profiler.py`)
Deep psychological profiling:
- Cognitive bias detection (disposition effect, overconfidence, loss aversion, recency bias, confirmation bias, gambler's fallacy)
- Emotional state analysis (fear, greed, frustration, euphoria, discipline)
- Personality trait profiling (risk tolerance, impulsivity, discipline, decision style, patience)
- Risk profile assessment (Kelly fraction, risk of ruin, expectancy)
- Personalized recommendations

**Usage:**
```bash
python scripts/psychology_profiler.py --source json --input trades.json --output psychology.json
```

### 5. Journal Generator (`journal_generator.py`)
AI-powered journal entry generation:
- Structured daily entries
- Pre-market, during-trade, post-trade sections
- Emotional state tagging
- AI-generated insights
- Lessons learned extraction
- Trade rating (1-5)
- Export to JSON, Markdown, HTML

**Usage:**
```bash
python scripts/journal_generator.py --source json --input trades.json --output journal.json --format md
python scripts/journal_generator.py --source json --input trades.json --output journal.html --format html
```

### 6. Risk Checker (`risk_checker.py`)
Real-time risk validation:
- Position size limits
- Daily loss limits
- Max open positions
- Stop loss enforcement
- Risk:reward ratios
- Position concentration
- Leverage limits
- Correlation limits
- Drawdown limits
- New trade pre-check

**Usage:**
```bash
python scripts/risk_checker.py --equity 100000 --positions positions.json --pnl daily_pnl.json
python scripts/risk_checker.py --new-trade "AAPL,100,150,145,165" --equity 100000 --positions positions.json
```

## Data Flow

```
Broker APIs → Trade Importer → Standardized Trade Objects
                                    ↓
                    ┌───────────────┼───────────────┐
                    ↓               ↓               ↓
         Performance Analyzer  Behavior Analyzer  Psychology Profiler
                    ↓               ↓               ↓
                    └───────────────┼───────────────┘
                                    ↓
                         Journal Generator
                                    ↓
                         Risk Checker (pre-trade)
```

## Trade Object Schema

```json
{
  "trade_id": "alpaca:AAPL:uuid",
  "broker": "alpaca",
  "symbol": "AAPL",
  "asset_class": "equity",
  "side": "long",
  "quantity": 100,
  "entry_time": "2026-07-26T14:30:00+00:00",
  "entry_price": 150.00,
  "exit_time": "2026-07-26T15:45:00+00:00",
  "exit_price": 152.50,
  "pnl": 250.00,
  "pnl_pct": 1.67,
  "fees": 1.00,
  "slippage": 0.50,
  "strategy": "momentum_scalper",
  "tags": ["gap_up", "high_volume"],
  "notes": "Strong premarket volume",
  "metadata": {}
}
```

## Integration with Hermes

### Cron Jobs
```json
{
  "name": "daily_performance_report",
  "schedule": "0 16 * * 1-5",
  "prompt": "Generate daily performance report from today's trades",
  "skills": ["clawhub-trading-journal-ai"]
}
```

### Telegram Integration
```bash
hermes send --to telegram:CHAT_ID "Daily report: $(python scripts/performance_analyzer.py --source json --input today_trades.json --format json | jq -r '.metrics.net_profit')"
```

### Pre-Trade Risk Check
```bash
# Before every trade
python scripts/risk_checker.py --new-trade "SYMBOL,QTY,ENTRY,STOP,TARGET" --equity 100000 --positions current_positions.json
```

## Output Formats

### JSON (default)
Structured data for programmatic use.

### Markdown (`--format md`)
Human-readable reports for Notion, Obsidian, etc.

### HTML (`--format html`)
Styled reports for browser viewing.

## Customization

### Adding Custom Risk Rules
```python
checker.add_rule(RiskRule(
    name="custom_rule",
    description="My custom rule",
    severity=RiskLevel.WARNING,
    check_function="check_my_rule",
    params={"threshold": 0.5}
))

def check_my_rule(self, params):
    # Custom logic
    return RiskCheckResult(...)
```

### Custom Behavioral Patterns
```python
analyzer._detect_my_pattern(trades)
analyzer._add_pattern(
    "My Pattern",
    "high",
    "Description",
    ["evidence"],
    ["trade_ids"],
    "Recommendation",
    "category"
)
```

### Custom Journal Templates
```python
# Extend JournalGenerator
class MyJournalGenerator(JournalGenerator):
    def _generate_entry(self, trade, ...):
        # Custom template
        return JournalEntry(...)
```

## File Structure

```
clawhub-trading-journal-ai/
├── SKILL.md
├── scripts/
│   ├── trade_importer.py
│   ├── performance_analyzer.py
│   ├── behavior_analyzer.py
│   ├── psychology_profiler.py
│   ├── journal_generator.py
│   ├── risk_checker.py
│   └── __init__.py
├── references/
│   └── trading_journal_guide.md
└── templates/
    ├── journal_template.md
    └── journal_template.html
```

## Dependencies

```bash
pip install yfinance pandas numpy
# Optional for advanced features:
pip install scikit-learn  # For correlation analysis
pip install plotly        # For chart generation in HTML reports
```

## Best Practices

1. **Run daily**: Import trades, analyze, generate journal
2. **Weekly review**: Check behavior patterns, psychology report
3. **Pre-trade**: Always run risk checker
4. **Monthly**: Review psychology profile, adjust rules
5. **Tag everything**: Strategy, setup type, emotional state
6. **Be honest**: Journal quality = improvement speed