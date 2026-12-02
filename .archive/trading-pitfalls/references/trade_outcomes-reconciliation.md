# trade_outcomes.json — Reconciliation from Ledger DB

**When**: `trade_outcomes.json` at `scripts/trade_outcomes.json` is missing or stale (persistent since 2026-08-06).

**Why**: Ledger-based performance metrics (win rate, total realized P&L) cannot be generated without this file. The `performanceText` field from broker dashboards frequently outputs outdated/incorrect data across desk contexts — always prioritize raw broker JSON snapshots.

**Source of Truth**: hermes ledger database at `C:\Users\germi\AppData\Local\hermes\trade_log\ledger.sqlite3`

**Reconciliation Command**:

```bash
# Query fill events from ledger_events table
sqlite3 "C:\Users\germi\AppData\Local\hermes\trade_log\ledger.sqlite3" "
SELECT event_id, event_type, occurred_at, symbol, side, status, price, quantity, reasoning
FROM ledger_events
WHERE event_type LIKE 'fill%'
ORDER BY occurred_at
"
```

```bash
# Run reconciliation Python script
python -c "
import sqlite3, json, os
conn = sqlite3.connect(r'C:\Users\germi\AppData\Local\hermes\trade_log\ledger.sqlite3')
cursor = conn.cursor()
cursor.execute(\"SELECT event_id, event_type, occurred_at, symbol, side, status, price, quantity, reasoning, payload_json, raw_payload_json FROM ledger_events WHERE event_type LIKE 'fill%' ORDER BY occurred_at\")
rows = cursor.fetchall()
outcomes = {'generated': __import__('datetime').utcnow().isoformat(), 'source': 'hermes-ledger-db', 'total_fill_events': len(rows), 'total_trade_cases': 0, 'trades': [], 'summary': {'total_trades': 0, 'total_realized_pnl': 0, 'winning_trades': 0, 'losing_trades': 0, 'neutral_trades': 0}}
for row in rows:
    (event_id, event_type, occurred_at, symbol, side, status, price, quantity, reasoning, payload_json, raw_payload_json) = row
    outcomes['trades'].append({'event_id': event_id, 'event_type': event_type, 'timestamp': occurred_at, 'symbol': symbol, 'side': side, 'status': status, 'price': price, 'quantity': quantity, 'reasoning': reasoning})
os.makedirs(r'C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\scripts', exist_ok=True)
with open(r'C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\scripts\trade_outcomes.json', 'w') as f:
    json.dump(outcomes, f, indent=2)
conn.close()
print(f'✅ Written {len(outcomes[\"trades\"])} trade outcomes')
print(f'   Source: {outcomes[\"source\"]}')
print(f'   Total fill events: {outcomes[\"total_fill_events\"]}')
print(f'   Summary: {outcomes[\"summary\"]}')
"
```

**Verification**: File exists at `scripts/trade_outcomes.json` with `total_fill_events` > 0 and `summary.total_trades` > 0.

**Stale data warning**: Do NOT use `performanceText` field from any broker dashboard — it frequently outputs outdated/incorrect data across desk contexts. Always prioritize raw broker JSON snapshots from the ledger DB.