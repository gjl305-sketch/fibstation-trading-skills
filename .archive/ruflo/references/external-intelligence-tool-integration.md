# External Intelligence Tool Integration Pattern

When integrating third-party dashboards/intelligence tools (like World Monitor) with Hermes trading infrastructure:

## Architecture

```
External Tool (World Monitor) → News/Signal Feed
         ↓
  Catalyst Finder Script (Python)
         ↓ (merges with)
  TradingView Scanner API (price data)
         ↓
  Alpaca/Moomoo Execution
```

## Pattern: Clone + Configure + Run + Wire to Trading

```bash
# 1. Clone external tool
git.com/<org>/<tool>.git
cd <tool># 2. Wire env vars from existing Hermes config
grep "^OPENROUTER_API_KEY=" $HERMES_HOME/.env | head -1
# Create .env.local (gitignored) with just what's needed

# 3. Start dev server (background, tracked)
terminal(command="cd /path/to/tool && npm run dev", background=true, timeout=600)

# 4. Verify health
curl -s http://localhost:PORT/health
```

## Variant Selection

Many tools ship multiple variants (finance/tech/energy). Choose the trading-relevant variant:
```bash
npm run dev:finance   # Financial markets focus
npm run dev:energy    # Oil/gas/commodity focus
npm run dev:tech      # Tech sector focus
```

## RSS Feed Integration

Tools with RSS feeds supplement TradingView price data for catalyst detection.
See `scripts/worldmonitor-catalyst-finder.py` for the working implementation.

## Catalyst Scoring Algorithm

```
Total Score = News Score + Alignment Bonus + Gap Bonus + Volume Bonus

News Score:      Sum of matched catalyst pattern scores (5-10 per pattern)
Alignment Bonus: News direction matches price direction (+15-20)
Gap Bonus:       Ross-style gap confirmation (30%+ = +20, 20%+ = +12, 10%+ = +6)
Volume Bonus:    Relative volume >= 3x = +8, >= 2x = +4

Gate: Only report if Total >= 12 (high-conviction threshold)
```

## World Monitor Specifics (2026-06-30)

- Repo: `koala73/worldmonitor` (by Elie Habib / koala73)
- Finance variant: `npm run dev:finance` on port 3000
- 500+ RSS news feeds across 15 categories
- 29 stock exchanges, commodities, crypto tracking
- Country Instability Index (CII) v8 stress scoring
- Cross-source signal convergence (military → economic → market)
- Tech: Preact + Vite + TypeScript, globe.gl + deck.gl maps
- AI: Ollama/Groq/OpenRouter for summarization
- License: AGPL-3.0-only
