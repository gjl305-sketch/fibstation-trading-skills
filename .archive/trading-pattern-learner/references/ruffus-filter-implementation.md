# Ruffus Filter Implementation

The `ruffus_filter()` function is the direct-wiring bridge between `learned_patterns.jsonl` and the scalper entry logic. It reads pattern data from disk and returns a signal score (`-1.0` to `+1.0`) that the scalper uses to skip or approve entry candidates.

## Wired Into

`profiles/hermes-trading/scripts/ruthless-momentum-scalper.py` (and should be copied to any other scalper script that uses the top-5 rotation entry pattern).

## Function Signature

```python
def ruffus_filter(symbol):
    """Query learned patterns for a symbol. Returns (signal, reason).
    
    signal = 1.0 (favorable), 0.0 (neutral), -1.0 (avoid)
    Reason string explaining the decision.
    """
```

## Signal Values

| Signal | Meaning | Condition | Example |
|--------|---------|-----------|---------|
| `-1.0` | AVOID — block entry | 0% win rate, avg PnL < -10%, ≥1 exit | FIEE: -20%, 7 losses, 0 wins |
| `-0.5` | SKIP — pipeline gap | >10 enters with 0 exits (data issue) | AMIX: 279 enters, 0 exits |
| `0.0` | Neutral — allow entry | No pattern data, no exits, or low confidence | New symbol, or symbol with enters but no exits |
| `+1.0` | FAVORABLE — log approval | Win rate ≥50% with ≥1 exit | DFNS: +66%, 1/1 exits |

## Integration Point

The filter is called in `execute_cycle()` Phase 2 (BUY core positions), right after the volume check:

```python
# === Ruflo pattern signal filter ===
signal, reason = ruffus_filter(sym)
if signal < 0:
    actions.append(f"RUFFUS SKIP {sym}: {reason}")
    log_decision(SCAN_ID, sym, "ruffus_skip",
        f"pattern filter blocked entry: {reason}",
        {"symbol": sym, "signal": signal, "reason": reason})
    continue
if signal > 0:
    actions.append(f"RUFFUS PASS {sym}: {reason}")
```

## Pattern File Path

The function reads from `HermesHome/logs/learned_patterns.jsonl`. It resolves the path relative to the script's own location:

```python
RUFLO_PATTERNS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "logs", "learned_patterns.jsonl"
)
```

This walks up from `profiles/<name>/scripts/` → `profiles/<name>/` → `HermesHome/` → `HermesHome/logs/learned_patterns.jsonl`.

## When to Copy to Other Scalpers

If a second scalper script (e.g., `moomoo-ruthless-scalper.py`) uses the same top-5 → entry pattern, copy both the `ruffus_filter()` function and the `RUFLO_PATTERNS_FILE` constant, plus the integration block after the volume check.

## Verification

After wiring, force-run the scalper and check for `RUFFUS SKIP` or `RUFFUS PASS` in the output. If `RUFFUS` lines don't appear, the filter is either not being reached (entry blocked earlier by volume/position limits) or the pattern file path is wrong.

```bash
python ruthless-momentum-scalper.py 2>&1 | grep RUFFUS
```
