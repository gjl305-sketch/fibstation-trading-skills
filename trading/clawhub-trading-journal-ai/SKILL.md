---
name: clawhub-trading-journal-ai
version: 1.0.0
description: AI-powered trading journal analysis from Clawhub.
category: trading
author: Clawhub
license: MIT
platforms: [linux, macos, windows]
tags: [trading, journal, analysis, ai, performance, psychology]
---

# Trading Journal AI (Clawhub)

## Description
An AI-powered trading journal analysis skill from Clawhub. Provides frameworks for automated trade logging, performance analysis, behavioral pattern detection, and psychological profiling for traders.

## Installation
Installed via: `hermes skills install clawhub/trading-journal-ai`

## Usage
This skill provides trading journal analysis capabilities:
- Automated trade import from broker APIs
- Performance analytics (win rate, expectancy, Sharpe, max drawdown)
- Behavioral pattern detection (revenge trading, overtrading, hesitation)
- Psychological profiling and bias identification
- Strategy attribution and edge analysis
- Risk management compliance checking
- Trade review workflows with AI-generated insights
- Journaling templates and prompts
- Export/reporting for tax and compliance

## Files
- `scripts/trade_importer.py` - Broker API trade import
- `scripts/performance_analyzer.py` - Performance metrics
- `scripts/behavior_analyzer.py` - Behavioral pattern detection
- `scripts/psychology_profiler.py` - Psychological profiling
- `scripts/journal_generator.py` - AI journal entries
- `scripts/risk_checker.py` - Risk compliance
- `references/trading_journal_guide.md` - Usage documentation

## Note
This is a placeholder skill for the Clawhub trading-journal-ai skill. The actual skill content would be fetched from the Clawhub registry (Codex/Claude Flow ecosystem). To use the actual Clawhub skill, install via Codex/Claude Flow CLI:
```bash
npx @claude-flow/cli skill install clawhub/trading-journal-ai
```