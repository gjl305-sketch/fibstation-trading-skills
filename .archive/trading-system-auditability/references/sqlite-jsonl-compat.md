# SQLite ↔ JSONL Coexistence Patterns

## The Fib Station Ledger Architecture

Fib Station's trade ledger uses a dual-storage model:

1. **SQLite** (`ledger.sqlite3`) — canonical, indexed, transactional store with projection tables (trade_cases, order_chains, positions). All reads go through this.
2. **JSONL** (`trades.jsonl`) — immutable migration evidence. Imported once at startup, never written to after migration.

The `TradeLedger` facade in `bridge/ledger.py` owns both. When `self.store` (SQLite) is present, all writes go to SQLite only. When absent, falls back to JSONL.

## Critical Pattern: Row Aliasing

SQLite columns use normalized names (`event_type`, `profile_id`, `quantity`, `event_id`, `occurred_at`). JSONL-era code expects legacy names (`action`, `agent`, `qty`, `id`, `ts`). The `_row()` method bridges this:

```python
@staticmethod
def _row(row: sqlite3.Row, *, include_raw: bool) -> dict[str, Any]:
    value = dict(row)
    value["id"] = value["event_id"]
    value["internal_id"] = value["event_id"]
    value["agent"] = value["profile_id"]
    value["action"] = value.get("event_type", "")  # CRITICAL ALIAS
    value["qty"] = value["quantity"]
    value["ts"] = value["occurred_at"]
    # ... JSON parsing for evidence, payload, raw_payload
```

Without `action = event_type`, any code doing `record["action"]` on a store-backed record throws `KeyError`. This broke 3 TypeScript tests (tradeLog, tradeLedgerEnrichment, performance_report).

## Critical Pattern: Validation Order in HTTP Handlers

Dataclasses with `__post_init__` validation (like `ExecutionCommand`) raise `ValueError` on invalid fields. HTTP handlers must guard BEFORE construction:

```python
# WRONG — ValueError escapes as 500
command = ExecutionCommand(
    idempotency_key=str(body.get("idempotencyKey") or ""),
    rationale=str(body.get("rationale") or ""),
    ...
)

# RIGHT — guard first, return graceful error
idempotency_key = str(body.get("idempotencyKey") or "").strip()
rationale = str(body.get("rationale") or "").strip()
if not idempotency_key or not rationale:
    return {"status": "rejected", "code": "missing_execution_context", "order": None}
command = ExecutionCommand(
    idempotency_key=idempotency_key,
    rationale=rationale,
    ...
)
```

## Critical Pattern: Server-Issued Auth

For Python-bridge dashboards, the HTTP handler constructs the principal, NOT the client:

```python
# WRONG — client can claim any capability
principal = LedgerPrincipal.from_dict(request.json.get("principal"))

# RIGHT — server constructs from session
session = self._resolve_session(self.headers.get("X-Fib-Session"))
principal = self._ledger_principal(
    account_ids=("*",),  # or session-specific
    profile_ids=("*",),
    environments=("*",),
    capabilities=("ledger:read",),
)
```

## Test Pattern: API vs Raw File I/O

When SQLite is the backing store, tests should read via the API, not raw files:

```typescript
// WRONG — JSONL not written when SQLite store is active
const lines = fs.readFileSync(path.join(tmp, 'trade_log', 'trades.jsonl'), 'utf8');
assert.equal(lines.length, 1);

// RIGHT — use the API
const count = py(`len(mod.load_trades())`, tmp);
assert.equal(JSON.parse(count.stdout.trim()), 1);
```

## Placeholder Count

SQLite INSERT with explicit column lists:

```python
columns = "col1,col2,...,col33"
placeholders = ",".join("?" for _ in range(33))  # count must match!
```

Off-by-one from copy-paste is common when columns are added/removed. Always verify against the actual column count.
