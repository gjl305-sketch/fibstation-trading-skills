# decision_log Schema Dualism + Multi-Account Files (2026-08-04)

When reading `decision_log.jsonl` for analysis or the pattern learner, **two
field conventions coexist in the same file** because the trading scripts changed
their logging schema mid-stream without a migration. A parser that reads only
one convention will silently drop the other half of the events.

## The two conventions

| Field role | LEGACY (older entries) | NEW (recent entries) |
|------------|------------------------|----------------------|
| Timestamp key | `ts` | `timestamp` |
| Reasoning text | `reasoning` | `reason` |
| Payload dict | `data` | `details` |
| Example action | `enter`, `exit`, `stop`, `scan`, `alert`, `skip` (with `data.{symbol,price,qty,gap_pct,rel_vol,stop,pct,...}`) | `scan`, `enter`, `arm_stop`, `arm_stop_verified`, `reconcile` (with `details.{equity,...}` / `details.{order_id,kind,stop_price}`) |

**Both conventions can appear in the SAME file** — don't pick one. Always parse
both:
```python
def payload(r):
    return r.get('data') or r.get('details') or {}
def reason(r):
    return r.get('reasoning') or r.get('reason')
def ts_of(r):
    return r.get('ts') or r.get('timestamp')
```

## Why this matters (bug I hit)

I wrote a first-pass parser that only read legacy fields
(`action=='exit'` + `data['pct']`). It returned **zero exits for today**
because today's entries used `timestamp`/`details`. The realized loss (QNME
-19.5%) only showed up after parsing both conventions. Rule: the action set and
field set can differ between days — re-scan for the union of keys before trusting
an empty result.

## Multi-account files

There are now **two** active decision logs, not one:

| File | Account |
|------|---------|
| `scripts/logs/decision_log.jsonl` | acct1 (Alpaca live #1) |
| `scripts/logs/decision_log_acct2.jsonl` | acct2 (Alpaca live #2) |

Both are written concurrently by the scalpers and both should be summed when
computing full realized P&L. The `trading-pattern-learner` skill's "canonical
path" section documents only the first file — if acct2 trades, its outcomes are
invisible to the learner until a second path is wired.

## Equity tracking (per-account daily P&L)

`scan` cycle-start events carry a live equity snapshot. Compute daily P&L as
`last scan equity - first scan equity` for the day, per file:
```python
eq = []
for r in today_rows:
    if r.get('action') == 'scan':
        d = r.get('data') or r.get('details') or {}
        if 'equity' in d:
            eq.append(d['equity'])
day_delta = eq[-1] - eq[0]   # current session P&L for that account
```

## Realized exit events

Realized closes appear as `action in ('exit','stop')`. The P&L percent lives in
`data['pct']` (legacy) or, in some exit paths, `data.get('pct')` — check both
`data` and top-level `pct`. `stop` events carry `entry_price` + `exit_price` +
`pct` (e.g. `hard stop -19.5% @ $0.69 | entry $0.86`).

## Verification

Cross-check parsed totals against the live scalper state files
(`scripts/moomoo_scalper_state.json` / `crypto_scalper_state.json`),
which carry `daily_stats.{date,trades,wins,losses,pnl}`. Discrepancy usually
means a field-convention or multi-account miss, not reality.
