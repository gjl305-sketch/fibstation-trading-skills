# DSPy Integration for Trading System Optimization

Use DSPy's declarative LM programming to replace/adjoin heuristic optimization rules with data-driven prompt optimization. This allows the system to learn from trade outcomes rather than relying on hardcoded parameter thresholds.

## Why DSPy Over Heuristic Optimization

| Feature | Heuristic (current) | DSPy |
|---------|-------------------|------|
| Parameter tuning | Fixed thresholds based on WR | Learned from historical data |
| Few-shot examples | Hardcoded in scan prompts | Auto-generated from best trades |
| Prompt quality | Manual | Auto-optimized via MIPRO |
| Adaptability | Manual recalibration | Data-driven, retrains on new data |
| Cost | Free (deterministic) | LLM calls during optimization |
| Speed | Instant | ~10-30 min per MIPRO run |

**Best approach**: Hybrid. Run heuristic optimization daily (fast, free, deterministic), and DSPy optimization weekly (deep, learns patterns heuristics miss). Compare optimization scores to validate improvements.

## Setup Requirements

DSPy v3.2.1+ installed in the Hermes venv:

```bash
/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/python -m pip install "dspy[openai]"
```

LM provider: OpenRouter via Headroom proxy or direct:

```python
import dspy

# Via Headroom (compressed context — good for optimization loops)
lm = dspy.LM(
    model="openai/gpt-4o-mini",  # or "anthropic/claude-sonnet-4"
    api_key="sk-or-v1-...",
    base_url="http://localhost:8787/v1"
)
dspy.settings.configure(lm=lm)
```

## Integration Pattern 1: Entry Decision Optimizer

Replace the heuristic scanner scoring (price movement 50pts, float 30pts, volume 20pts) with a learned DSPy module that predicts entry probability from historical trade parameters.

**Training data source**: `trade_outcomes.json` → extract features + win/loss labels

**Implementation sketch** (see the DSPy skill's `references/hermes-integration.md` for the full pattern):

```python
import json, dspy
from dspy.teleprompt import BootstrapFewShot

class EntryPredictor(dspy.Signature):
    """Predict trade outcome from entry parameters."""
    gap_pct = dspy.InputField()
    rel_vol = dspy.InputField()
    dollar_vol = dspy.InputField()
    spread_pct = dspy.InputField()
    macd_bullish = dspy.InputField()
    strength = dspy.InputField()
    outcome = dspy.OutputField(desc="win or loss")

def accuracy(example, pred, trace=None):
    return example.outcome == pred.outcome

# Build trainset from trade_outcomes.json
trainset = []
with open("scripts/trade_outcomes.json") as f:
    data = json.load(f)
    for t in data.get("trades", []):
        if t.get("pnl") is None:
            continue
        features = t.get("features", {})
        trainset.append(dspy.Example(
            gap_pct=features.get("gap_pct", 0),
            rel_vol=features.get("rel_vol", 0),
            dollar_vol=features.get("dollar_vol", 0),
            spread_pct=features.get("spread_pct", 0),
            macd_bullish=features.get("macd_bullish", 0),
            strength=features.get("strength", 0),
            outcome="win" if t["pnl"] > 0 else "loss"
        ).with_inputs("gap_pct", "rel_vol", "dollar_vol", "spread_pct", "macd_bullish", "strength"))

optimizer = BootstrapFewShot(metric=accuracy, max_bootstrapped_demos=5)
optimized = optimizer.compile(dspy.Predict(EntryPredictor), trainset=trainset)
optimized.save("scripts/models/entry-optimizer-v1.json")
```

## Integration Pattern 2: Optimized Scanner Prompts

The scanner cron jobs run every 3 minutes with fixed prompts. DSPy's MIPRO optimizer can iteratively refine these prompts to maximize candidate quality.

**Training data**: `scanner_log.json` → scanner name + query → did it produce a winning trade?

**Note**: This is a weekly/deep-optimization pattern. Do NOT run MIPRO on every cron tick — it costs ~$0.50-2.00 per run depending on model and trial count. Schedule it as a separate weekly cron job (e.g. Sunday) that produces optimized prompt text, which then gets used by the daily scanners.

## Integration Pattern 3: Pattern Learning from Trade Outcomes

DSPy can produce structured pattern descriptions from historical trade clusters, replacing the manual pattern analysis in `learned_patterns.json`:

```python
class ExtractPattern(dspy.Signature):
    """Given a cluster of winning trades, describe the common pattern in one sentence."""
    winning_trades = dspy.InputField(desc="JSON array of winning trade objects")
    losing_trades = dspy.InputField(desc="JSON array of losing trade objects for contrast")
    pattern = dspy.OutputField(desc="one-sentence pattern description")
    confidence = dspy.OutputField(desc="0.0-1.0 how confident in this pattern")
    parameters = dspy.OutputField(desc="recommended parameter changes as JSON")

pattern_extractor = dspy.ChainOfThought(ExtractPattern)
```

## When to Use Each Approach

| Situation | Use |
|-----------|-----|
| Daily optimization (fast, free) | Heuristic (existing scanner-auto-optimizer) |
| Weekly deep optimization | DSPy MIPRO on scanner prompts |
| New strategy parameter discovery | DSPy EntryPredictor on trade_outcomes.json |
| Pattern description from trade clusters | DSPy ChainOfThought extraction |
| Verifying DSPy improvements | Compare optimization_score before/after DSPy |

## File Locations

- Optimized models: `C:\Users\germi\AppData\Local\hermes\scripts\models\*.json`
- Training data: `C:\Users\germi\AppData\Local\hermes\scripts\trade_outcomes.json`
- DSPy integration scripts: `C:\Users\germi\AppData\Local\hermes\scripts\dspy-*.py`

## Known Pitfalls

| Trap | Fix |
|------|-----|
| DSPy hub-installed = no edits to main SKILL.md | Cannot patch the DSPy skill itself. Add integration notes HERE instead. |
| BootstrapFewShot needs 10+ examples | With only 28 trades (17.9% WR), use all completed trades. Consider data augmentation from paper trades. |
| MIPRO costs real tokens | Limit `num_trials=30` for first run, monitor cost on OpenRouter dashboard |
| DSPy LM configured once per session | If you switch models mid-optimization, re-call `dspy.settings.configure(lm=...)` |
| Headroom proxy may not cache DSPy API calls | DSPy sends varied prompts each optimization iteration — compression still helps but cache hit rate will be low. Ensure `compress_tool_outputs` is enabled. |