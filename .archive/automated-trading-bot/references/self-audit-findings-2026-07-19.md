# Trading System Self-Audit — 2026-07-19 Findings

Brutal-truth audit of the Hermes trading stack, verified against live broker data. Use as a checklist when auditing again — probe these failure modes first.

## Verified Account State (Alpaca paper PA3KYCQ9AO80)

- Equity $85,787 — down 34% in one month ($159K → $85.7K)
- 697 trades, 38.6% win rate, total P&L -$32,010, avg hold 142.8 min
- Open positions: ALL short, ZERO stop orders live on any of them
  - CRNX -1000 @ $83.49 = 97% of equity in ONE short (ruin-level concentration)
  - FBRX -6 @ $43.20, -13.1% loser left open
  - TRAX -168 @ $36.70
- Jul 17 fills show the losing pattern: buy mid-spike, panic-sell minutes later
  (TGHL -5.4% in 11 min, DXST -5.2% in 3h)

## Failure Modes Found (probe these first in any audit)

1. **Stops exist in docs, not at broker.** "6% hard stop / 3% trailing" is written in
   skills and memory, but `get_orders(status=open)` returned `[]` — no stop orders
   existed on any position. Check the broker, not the notes. Every entry must be a
   bracket order (`order_class="bracket"`, stop_loss + take_profit legs) so the stop
   survives even if every agent process dies.

2. **Claimed logs don't exist.** `decision_log.jsonl` — zero files found in the entire
   hermes tree. `trade_outcomes.json` — not found. `scanner_log.json` — 1 stale entry
   from Jun 30. Win-rate/pattern claims built on absent data are unverifiable.
   Verify files exist before citing stats. Rebuild outcomes from broker FILL activity
   (`get_account_activities(activity_types=["FILL"])`) — the broker is the source of
   truth, not local files.

3. **Concentration risk.** 97% of equity in a single short. Cap: no position > 25%
   of equity market value. Check `get_all_positions` before sizing new entries.
   Close losers >10% against you instead of letting them bleed.

4. **Strategy–fills mismatch.** Documented strategy: buy pullback on 30%+ gappers
   with 1-min confirmation. Actual fills: chase mid-spike, sell lower minutes later.
   Compare intended rules against actual FILL records, not against what the agent
   says it does.

5. **Cron jobs dead-on-arrival.** `germ-forward-test` scheduled but `last_run_at=null`
   — had no script attached. Verify every cron has a script AND has actually fired.

6. **EOD flatten jobs exist but positions held overnight/weekend.** Either crons
   failing silently or positions opened after flatten window. Check execution logs.

## Audit Method (repeatable)

```bash
# 1. Broker truth — never trust local claims
alpaca get_account_info / get_all_positions / get_orders(status=open)
alpaca get_account_activities(activity_types=["FILL"])
alpaca get_portfolio_history(period="1M", timeframe="1D")

# 2. Log existence
find $HERMES_HOME -name "decision_log.jsonl" -o -name "trade_outcomes.json"

# 3. Cron reality
cronjob(action="list")  # check last_run_at is non-null and recent
```

## Reporting Rule

Report outcomes faithfully with numbers: equity curve, win rate, positions, open
orders. "System healthy" without broker numbers is not an audit.
