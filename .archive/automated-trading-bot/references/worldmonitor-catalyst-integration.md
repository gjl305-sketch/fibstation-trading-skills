# World Monitor Catalyst Integration

**Date**: 2026-06-30
**Source**: Deploying World Monitor (github.com/koala73/worldmonitor) as external catalyst finder

Pattern for integrating external intelligence dashboards into the scanner → execute pipeline.

## When to Use

- You need catalyst prediction beyond what price/volume scanners provide
- News/FDA/earnings/geopolitical events move markets before price does
- Your scanner-only approach has high false-positive rate on gap scans

## Components

| Component | Location | Purpose |
|-----------|----------|---------|
| World Monitor dashboard | `localhost:3000` | Real-time finance radar, 29 exchanges, 500+ RSS feeds |
| Catalyst finder script | `scripts/worldmonitor-catalyst-finder.py` | Scans Google News RSS + TV premarket, outputs ranked symbols |
| Catalyst output JSON | `worldmonitor/catalyst_output.json` | Structured scores; consumed by trading scripts as bonus signal |

## Integration Point

In your trading script's entry logic, after Level 2 confirmation, add catalyst check:

```python
# After L2 confirms
catalyst_bonus, catalyst_patterns = check_catalyst(symbol)
combined_score = neural_confidence + (catalyst_bonus / 100)
if combined_score >= NEURAL_THRESHOLD:
    # proceed to execute
```

## Setup

```bash
git clone https://github.com/koala73/worldmonitor.git
cd worldmonitor
npm install
# Finance variant (world, tech, finance, commodity, happy, energy available)
npx cross-env VITE_VARIANT=finance vite --host 0.0.0.0 --port 3000
```

All features work without API keys. Optional: add `OPENROUTER_API_KEY` for AI summarization.

## Known. **Stale data**: Always check `scan_time` in catalyst_output.json. Reject if > 60 min old.
2. **Low liquidity Ross targets**: Price-only gap targets with no news confirmation can be pumps. Require 30-80% gap sweet spot (not > 200%).
3. **Memory pressure**: When persistent memory store is at capacity, consolidate using `replace` to merge overlapping entries before adding new ones.
4. **Ruflo neural undertrained**: < 100 trades = 0.33 confidence. Use local heuristic fallback (see trading-system-optimization/references/external-intelligence-fusion.md).

## A/B Test Pattern

When adding a new signal source (catalyst finder), create a parallel `_neural.py` variant of your trading script instead of modifying the baseline. Both write to the same decision_log.jsonl with a `variant` field. Merge after 2+ consecutive winning weeks with 20+ trades per variant.
