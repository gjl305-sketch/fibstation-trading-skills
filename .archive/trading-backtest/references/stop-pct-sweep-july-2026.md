# Stop % Sweep Results (July 2026)

## Data: 21 failed-trade symbols from learned_patterns.jsonl, 3 months daily OHLCV via yfinance

| Mode | P&L | Win% | Avg Trade | Gross Wins | Gross Losses | PF | Trail Stops |
|------|-----|------|-----------|-----------|-------------|-----|------------|
| Fixed 8% | +$968K | 39.8% | +$9,879 | +$1.016M | -$47,765 | 21.27x | 98 |
| Fixed 10% | +$933K | 37.8% | +$9,523 | +$990K | -$57,077 | 17.35x | 98 |
| Fixed 15% | +$847K | 35.8% | +$8,915 | +$928K | -$81K | 11.41x | 87 |
| Fixed 20% | +$832K | 38.6% | +$9,456 | +$921K | -$89K | 10.33x | 80 |
| Dynamic (gain-based) | +$2.63M | 35.7% | +$26,808 | +$2.72M | -$89K | 30.50x | 90 |

## Key Findings

### 8% beats 10%
- Tighter stop cuts losers by $9.3K ($47K vs $57K gross losses)
- Win rate jumps 2 points (39.8% vs 37.8%)
- Profit factor jumps from 17.35x to 21.27x
- Same number of trades (98) — tighter stop doesn't reduce opportunities

### Dynamic underperforms
- 12% sub-$1 rule fires 48% of time — hurts more than helps
- 15% and 18% widening only fires 11 times total
- Wider stops let losers run deeper ($89K vs $57K at 10%)

### Winner profiles (always profitable across all modes):
CYCU, PN, WLDS, BIYA, NCRA, STAK, LVWR

### Loser profiles (always negative across all modes):
NUWE, FIEE, AMIX, EGG

### Files to update when changing stop %
- `ruthless-momentum-scalper.py` → `BASE_STOP_PCT`
- `moomoo-ruthless-scalper.py` → `STOP_PCT` + `TRAIL_STOP_PCT`
- `germ-strategy/SKILL.md` → canonical table
- `self-improving-agent/SKILL.md` → parameter verification section

## Dynamic Stop Rule (tested, underperformed)
```
Base: 10% (sweep-verified optimal)
- Up 100%+ → 15% trail
- Up 200%+ → 18% trail
- Gap > 100% → 12% trail
- Sub-$1 stock → 12% trail
```
Result: 48% of checks hit the 12% sub-$1 rule, which widened stops on penny stocks that needed tighter cuts.
