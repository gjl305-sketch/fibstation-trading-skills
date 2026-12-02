# Cross-ETF Divergence Detection Enhancement

## Pattern: Sector Rotation Detection via Put/Call Ratio

When analyzing QQQ (tech) vs SPY (broad market) fractal setups:

```python
# Count puts/calls in fractal zone (25-45 DTE)
qqq_puts = sum(1 for s, d in fractal if d['ul'] == 'QQQ' and d['typ'] == 'put')
qqq_calls = sum(1 for s, d in fractal if d['ul'] == 'QQQ' and d['typ'] == 'call')
spy_puts = sum(1 for s, d in fractal if d['ul'] == 'SPY' and d['typ'] == 'put')
spy_calls = sum(1 for s, d in fractal if d['ul'] == 'SPY' and d['typ'] == 'call')

# Divergence signal classification
if qqq_puts > qqq_calls and spy_puts > spy_calls:
    div_signal = "CONSENSUS BEARISH"
elif qqq_calls > qqq_puts and spy_calls > spy_calls:
    div_signal = "CONSENSUS BULLISH"
elif qqq_calls > qqq_puts:
    div_signal = "QQQ-HEAVY BULLISH (tech leadership)"
elif qqq_puts > qqq_calls:
    div_signal = "QQQ-HEAVY BEARISH (tech weakness)"
else:
    div_signal = "none"
```

## Actionable Interpretation

| Signal | QQQ Pattern | SPY Pattern | Trade Bias |
|--------|-------------|-------------|------------|
| QQQ-HEAVY BULLISH | Calls > Puts in fractal zone | Any | **Long QQQ calls**, avoid SPY |
| QQQ-HEAVY BEARISH | Puts > Calls in fractal zone | Any | **Long QQQ puts**, favor QQQ over SPY |
| CONSENSUS BEARISH | Puts dominant | Puts dominant | Short both or long both puts |
| CONSENSUS BULLISH | Calls dominant | Calls dominant | Long both calls |
| Mixed/None | Asymmetric | Asymmetric | No clear signal, monitor |

## June 22, 2026 Example
- QQQ: 76 calls / 39 puts → Tech bullish bias
- SPY: 19 puts / 11 calls → Market defensive  
- Signal: **Mixed (sector rotation)** — favor QQQ long calls over SPY