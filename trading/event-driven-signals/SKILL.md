---
name: event-driven-signals
description: >
  Event-driven strategy using sentiment-scored signals from news, announcements,
  and macro events. LLM scores events -1.0 to 1.0, time-decayed and combined
  with technical signals. Based on Vibe-Trading pattern. Use when catalyst-driven
  trades need sentiment overlay on top of price action.
category: trading
---

# Event-Driven Signal Engine

Combine news sentiment with technical signals. Events decay over time.

Based on: Vibe-Trading (HKUDS/Vibe-Trading).

## When This Applies

- Catalyst-driven trades (earnings, FDA, macro announcements)
- Combining news sentiment with price action signals
- Adding confirmation layer to momentum entries

## Event CSV Schema

```csv
date,event_type,score,source,summary
2026-07-20,earnings,0.8,scanner,Q4 revenue beat by 30%
2026-07-20,macro,-0.5,news,Central bank raised rates 25bp
2026-07-20,insider,0.4,sec_filing,CEO bought 5M shares
```

| Field | Type | Description |
|-------|------|-------------|
| date | YYYY-MM-DD | Knowable date (after-close = next trading day) |
| event_type | str | earnings / macro / policy / sentiment / insider / technical_break |
| score | float | -1.0 (extreme bearish) to 1.0 (extreme bullish) |
| source | str | Data source tag |
| summary | str | One sentence, no commas |

## Time Decay

Events lose impact exponentially:

```python
import numpy as np
import pandas as pd

def compute_event_signal(event_df, dates, decay_lambda=0.1,
                         min_score=0.2, lookback=30):
    """Time-decayed event signal [-1.0, 1.0]"""
    event_df = event_df[event_df["score"].abs() >= min_score].copy()
    event_df["date"] = pd.to_datetime(event_df["date"])
    signal = pd.Series(0.0, index=dates)
    for trade_date in dates:
        mask = (event_df["date"] <= trade_date) & \
               (event_df["date"] >= trade_date - pd.Timedelta(days=lookback))
        relevant = event_df[mask]
        if relevant.empty:
            continue
        days_since = (trade_date - relevant["date"]).dt.days.values
        scores = relevant["score"].values
        decayed = scores * np.exp(-decay_lambda * days_since)
        signal[trade_date] = np.clip(decayed.sum(), -1.0, 1.0)
    return signal
```

## Signal Combination

```python
def combine_signals(tech_signal, event_signal, alpha=0.6):
    """60% technical, 40% event by default"""
    combined = alpha * tech_signal + (1 - alpha) * event_signal
    return combined.clip(-1.0, 1.0)
```

## LLM Scoring Prompt

```
Score this news impact on stock price.
-1.0 = extreme bearish, 0.0 = neutral, 1.0 = extreme bullish.
Output ONE number only.

News: {content}
Score:
```

## Integration With Your Stack

- **germ-strategy** = technical signal source (price action primary)
- **event-driven-signals** = sentiment overlay (confirmation only)
- **Combined**: technical 60% + event 40%
- Events logged in `decision_log.jsonl`

## Pitfalls

- Look-ahead: event date must be "knowable date", not occurrence date
- Deduplicate by (date, event_type) — same event from multiple sources
- Event sparsity is normal — most days have no events, signal = 0
- Fix prompt template to prevent scoring drift across model versions
