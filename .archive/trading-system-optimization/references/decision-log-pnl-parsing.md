# Decision-Log P&L Parsing (the reliable way to read true performance)

The authoritative ledger (`trade_log/ledger.sqlite3`, table `trade_cases`) can be
zeroed (`realized_pnl = 0.00` across all cases) while the decision logs hold the
real outcomes. When the ledger reads zero or a win rate reads 0% / absurd, do NOT
trust it — hand-parse the decision logs.

## Where the real data lives

```
desks/alpaca-1/logs/decision_log.jsonl            # equity
desks/alpaca-1/logs/decision_log_crypto.jsonl     # crypto
desks/alpaca-2/logs/decision_log.jsonl            # equity
desks/alpaca-2/logs/decision_log_acct2.jsonl      # equity (acct2 naming)
desks/alpaca-2/logs/decision_log_crypto.jsonl     # crypto
desks/moomoo/logs/decision_log.jsonl              # moomoo
```

## Event shape (equity exit)

```json
{"ts": "2026-08-10T13:47:55Z", "symbol": "SCKT", "action": "stop",
 "reasoning": "hard stop hit -20.3% @ $2.08 | entry $2.61",
 "data": {"symbol": "SCKT", "exit_price": 2.08, "entry_price": 2.61, "pct": -0.203}}
```

Key facts:
- The P&L field is **`data.pct`** (a fraction, e.g. `-0.203` = -20.3%), NOT
  `pnl_pct` / `pnl` / `realized_pnl`. Crypto logs carry dollar P&L under
  `data.pnl` / `pnl` instead — check both.
- Exit actions: `exit`, `stop`, `scale`, `eject`, `close`, `booked`, `sell`,
  `flat`. `quick_scalp` and `broker_exit` are also exit-ish but `broker_exit`
  can carry impossible values (see phantom winners below).
- Tolerant JSONL: some lines won't parse — skip them, don't fail.

## Parsing recipe (equity — pct)

```python
import json, os, glob

for f in sorted(glob.glob('desks/*/logs/decision_log*.jsonl')):
    desk = f.split(os.sep)[1]
    pcts = []
    with open(f, encoding='utf-8', errors='ignore') as fh:
        for line in fh:
            line = line.strip()
            if not line: continue
            try: d = json.loads(line)
            except: continue
            action = d.get('action') or d.get('event') or d.get('event_type') or ''
            if action not in ('exit','stop','scale','eject','close','booked','sell','flat'):
                continue
            data = d.get('data') or {}
            p = data.get('pct') if isinstance(data, dict) else None
            if p is None and isinstance(d.get('details'), dict):
                p = d['details'].get('pct')
            if p is None: continue
            try: pcts.append(float(p))
            except: pass
    if pcts:
        wins = sum(1 for p in pcts if p > 0)
        losses = sum(1 for p in pcts if p < 0)
        deep = sum(1 for p in pcts if p < -0.11)   # stops deeper than the 10% canonical
        print(f'{desk}: exits={len(pcts)} wins={wins} losses={losses} '
              f'WR={wins/len(pcts)*100:.1f}% deep_stops={deep} '
              f'min={min(pcts)*100:.1f}% max={max(pcts)*100:.1f}%')
```

## Parsing recipe (crypto — dollar P&L)

```python
# Crypto decision logs carry dollar P&L, not pct:
#   p = d.get('pnl') or d.get('realized_pnl') or d.get('realized_pl') or d.get('pnl_usd')
#   (also check d['data'] and d['details'] sub-dicts)
# Sum positive/negative separately for gross win / gross loss → profit factor.
```

## Two things that corrupt the numbers

1. **Phantom winners** — `broker_exit` events with `+401%`, `+1448%`, `+163%` are
   dust residues (qty 0.000000001) or broken entry-price capture, NOT real trades.
   Exclude exits where `|pct| > 500%` before computing any aggregate.
2. **Stop blow-through** — `stop` events whose `data.pct` is deeper than -10%
   (e.g. -20%, -22%, -43.9%) mean the protective order armed too late or as a
   non-filling limit. This is the #1 negativity driver: a -10% stop that actually
   exits at -20% doubles the intended loss.

## Observed baseline (2026-08-25) — for comparison

| Desk | Exits | WR | Avg loss | Stops >10% deep |
|---|---|---|---|---|
| alpaca-1 equity | 13 | 0% | -17.0% | 85% |
| alpaca-2 equity | 17 | 0% | -15.1% | 71% |
| alpaca-1 crypto | 262 | 32% | — | PF 1.86, +$300 |
| alpaca-2 crypto | 106 | 25% | — | PF 0.95, -$101 |

Equity was net-negative because stops filled at -15% to -17% average, not -10%.
Crypto was roughly breakeven (alpaca-1 positive, alpaca-2 slightly negative).
The strategy (top-5 rotation, 10% stop) was NOT the problem — stop *execution* was.
