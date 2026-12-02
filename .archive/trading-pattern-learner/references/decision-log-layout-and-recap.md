# Decision Log Layout & Performance Recap (multi-desk, 2026-08)

## Finding the LIVE logs (path migration)

The active live desk logs are **NOT** under `AppData\Local\hermes\scripts\logs\`
anymore. They moved to a per-desk structure on the Desktop trading system.

**Canonical way to locate the live project root:** the Fib Station health endpoint
reports `project_root`:

```bash
curl -s http://127.0.0.1:5000/api/health
# ... "project_root": "C:\\Users\\germi\\Desktop\\trading-system-overhaul-2026-07-23" ...
```

Live desk decision logs (one per execution desk):

```
C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\desks\
  alpaca-1\logs\decision_log.jsonl
  alpaca-2\logs\decision_log_acct2.jsonl
  moomoo\logs\decision_log.jsonl
```

**PITFALL — many stale copies exist.** Searching the filesystem for
`decision_log*.jsonl` returns 10+ paths from old builds and archives:
`trading-overhaul-clean-build\...`, `archive_cleanup_20260807\...`,
`C:\Users\germi\scripts\decision_log.jsonl`, `scripts.bak-20260806-stale\...`,
and OneDrive Desktop archive copies. Trust ONLY the path under the Fib
`project_root`, and confirm freshness via the newest timestamp (the live desks
log at scan cadence, so newest should be within minutes/tens of minutes).

## Per-desk schema + action vocabularies (divergent!)

Each desk logs to its own file with a **different action vocabulary**. Do not
assume the fields/actions from one desk generalize to another.

| Desk | Representative actions | Notes |
|------|------------------------|-------|
| alpaca-1 | `market_status`, `scan`, `low_confidence`, `enter`, `order_canceled_timeout`, `buy_canceled`, `skip_entries`, `stop`, `watchlist_add`, `adopt`, `scalp_buy_canceled`, `stop_coverage_sweep`, `stop_vanished`, `stop_gap_repaired`, `eod_flat`, `crypto_*` | **No equity field in scan events** — cannot get $ P&L from its log alone |
| alpaca-2 | `enter`, `reconcile`, `skip`, `fill`, `arm_stop`, `arm_stop_verified`, `stop`, `market_status`, `ghost_chase_skip`, `eod` | `scan` events carry `data.equity` → reliable $ P&L source |
| moomoo | `order_canceled_timeout`, `enter`, `stop_alert_dry`, `adopt`, `entry_corrected`, `stop`, `stop_breach_deferred`, `stop_unsupported`, `stop_coverage_sweep`, `exit_repriced`, `buy_unconfirmed`, `eod_flat`, `eod`, `eod_summary` | `scan` events carry `data.equity` (paper SIMULATE, ~$400-460K) |

## Schema dualism (in addition to references/decision-log-schema-dualism.md)

Older entries use `data`/`reasoning`; newer entries use `details`/`reason`.
When parsing, always read BOTH key pairs and fall back:

```python
d = r.get("data") or r.get("details") or {}
reason = d.get("reason") or r.get("reason") or r.get("reasoning")
```

Malformed/partial lines are common mid-write (file grows while tailing). Parse
defensively line-by-line with `try/except json.loads` and skip failures; never
let one bad line kill the whole read. Use `encoding='utf-8', errors='ignore'`.

## The reliable P&L recap method (learned 2026-08-13)

**DON'T** compute performance from `pct`-bearing `exit`/`stop` actions alone.
Most positions never get a pct-bearing close recorded, so `pct`-summed recaps
massively undercount (e.g. alpaca-2 has 215 enters / 108 fills but pct-bearing
closes number only ~13 over 2 weeks). A pct-sum recap will look like "all
losses" because the only recorded pct closes are stops.

**DO** reconstruct daily $ P&L from the `scan`-event equity track:

```python
eq_pts = sorted((dt_et(r), float(d["equity"])) for r in rows
                if r.get("action") == "scan"
                and (d := (r.get("data") or r.get("details") or {})).get("equity") is not None)
# per-day: open = first eq of day, last = final eq of day, day_delta = last - open
```

This gives real dollar deltas per day per desk (`desks` whose `scan` events log
`equity`). For desks that DON'T log equity (alpaca-1), fall back to the live
account proxy on the Fib server:

```bash
# alpaca-2 (live) — portfolio_value field is current equity
curl -s http://127.0.0.1:5000/api/hermes/alpaca-2/account
```

Note: not every desk has a proxy route (alpaca-1 route returned 404 — `Not
found: /api/hermes/alpaca-1/account`). Route names are not guaranteed to match
the desk folder name.

## Recap presentation (user preference)

For a "how's trading performance" query, Germ wants: current live equity
(portfolio value + buying power + cash), a compact per-day $-delta table for
the last ~6-10 sessions, the net over the window, and a plain-language
"bottom line." Keep it terse, no prose padding, flag red days and losing desks.
