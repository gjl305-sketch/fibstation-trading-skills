# Durable Object Trading Architecture

## Pattern: Persistent WebSocket via DO

Each trading account gets its own Durable Object instance. The DO maintains:
- Persistent WebSocket connection to Alpaca (24/7 for crypto)
- Broadcasts to connected dashboard clients
- Stores state in D1 (trade history, position snapshots)
- Caches in KV (account state, market ticks)
- Integrates with Honcho for memory

```
Dashboard Client ←WS→ HermesMarketAgent DO ←WS→ Alpaca
                      ↕ D1 (trade_updates, position_snapshots)
                      ↕ KV (account state, market ticks)
                      ↕ Honcho (user modeling)
```

## DO Class Structure

```typescript
export class HermesMarketAgent {
  private state: DurableObjectState;
  private env: MarketDataEnv;
  private alpacaWs: WebSocket | null = null;
  private clients: Set<WebSocket> = new Set();
  
  async fetch(request: Request): Promise<Response> {
    const url = new URL(request.url);
    const action = url.searchParams.get('action');
    
    switch (action) {
      case 'connect': return this.handleConnect(request);
      case 'subscribe': return this.handleSubscribe(request);
      case 'status': return this.handleStatus();
      case 'honcho': return this.handleHoncho(request);
      default: return this.handleConnect(request);
    }
  }
}
```

## Wrangler Config

```toml
[durable_objects]
bindings = [
  { name = "MARKET_DATA_DO", class_name = "HermesMarketAgent" }
]

[[migrations]]
tag = "v6"
renamed_classes = [
  { from = "MarketDataDO", to = "HermesMarketAgent" }
]

[[d1_databases]]
binding = "TRADING_DB"
database_name = "hermes-trading-db"
database_id = "..."

[[kv_namespaces]]
binding = "TRADING_CACHE"
id = "..."
```

## D1 Schema

```sql
CREATE TABLE trade_updates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id TEXT NOT NULL,
  event TEXT NOT NULL,
  symbol TEXT NOT NULL,
  side TEXT, qty TEXT, price TEXT, status TEXT,
  raw_data TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE position_snapshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id TEXT NOT NULL,
  positions_json TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## Key Pitfalls

1. **renamed_classes required** — Cannot use `new_sqlite_classes` on a class that was previously deployed with `new_classes`. Must rename first.
2. **Old class must be exported** — Wrangler validates all previously-deployed DO classes have matching exports.
3. **Connection limit 1** — Alpaca limits 1 WS connection per endpoint. The DO serializes access.
4. **Binary vs text frames** — Trade updates use binary on paper API; market data uses text.
5. **Honcho localhost** — CF Worker cannot reach localhost:8000. Use Honcho cloud or expose via tunnel.

## Session Reference

- 2026-05-31: Built full DO-based trading architecture with D1 + KV + Honcho
- Deployed as hermes-trading v6 with HermesMarketAgent DO
- D1 schema: 5 tables (trade_updates, position_snapshots, orders, strategy_signals, honcho_sync)
