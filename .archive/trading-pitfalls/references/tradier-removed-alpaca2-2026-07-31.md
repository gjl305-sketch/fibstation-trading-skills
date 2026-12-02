# Tradier Removed → Second Alpaca Desk (alpaca-2)

**Date:** 2026-07-31  
**User rule:** "there's no more tradier i needs to be replace by the second alpaca account"

## Mapping

| Old | New |
|-----|-----|
| broker id `tradier` | broker id **`alpaca-2`** |
| profile `tradier` | profile **`hermes-trading-2`** |
| TradierStreamAdapter market/account | `AlpacaMarketStreamAdapter` + `AlpacaAccountStreamAdapter` with `broker="alpaca-2"` |
| `TRADIER_*` tokens | **`ALPACA_LIVE_DATA_API_KEY` + `ALPACA_LIVE_DATA_SECRET_KEY`** (aliases `ALPACA_API_KEY_2` / `ALPACA_SECRET_KEY_2`) |
| `/api/hermes/tradier/orders` | `/api/hermes/alpaca-2/orders` |
| stream keys `tradier:market|account` | **`alpaca-2:market|account`** |

## Dual-key pattern (required)

- **Desk 1** (`hermes-trading` / broker `alpaca`):
  - Paper trade_updates: `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` (PK…)
  - Prefer LIVE_DATA keys for market data when available
- **Desk 2** (`hermes-trading-2` / broker `alpaca-2`):
  - Live market + second account: `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY` (AK…)
  - Account WS: `wss://api.alpaca.markets/stream` when key starts with `AK` (unless `ALPACA_2_PAPER=1`)

Helper in Fib server: `_alpaca_key_pair(env, prefer_live_data=True|False)`.

## Files touched (canonical tree)

```
Desktop/trading-system-overhaul-2026-07-23/
  bridge/topology.py          # tradier profile gone; hermes-trading-2 → alpaca-2
  bridge/contracts.py         # BROKERS = {alpaca, moomoo, alpaca-2}
  bridge/streams/supervisor.py
  bridge/streams/alpaca.py    # profile_id + broker + paper kwargs on adapters
  bridge/auto_execution.py, diagnostics.py, execution_grants.py,
  bridge/orchestrator.py, trade_identity.py, execution_ledger.py
  scripts/windows_fib_station_server.py
    - drop TradierStreamAdapter import
    - register alpaca-2 market+account instead of tradier
    - scanner-sync also targets alpaca-2
  .env                        # mirror LIVE_DATA keys from Hermes .env
```

## Verification (must curl — do not claim from code alone)

```bash
curl -s http://127.0.0.1:5000/api/streams/status | python -c "
import sys,json
d=json.load(sys.stdin)
print(sorted((d.get('streams') or {})))
"
# Expected keys ONLY:
# alpaca:market, alpaca:account, moomoo:market, moomoo:account,
# alpaca-2:market, alpaca-2:account
# NO tradier:*
```

Topology check:
```python
from bridge.topology import AgentTopologyRegistry
for r in AgentTopologyRegistry.all():
    print(r.profile_id, r.execution_broker, r.read_brokers)
# hermes-trading-2 exec= alpaca-2 ; default read includes alpaca-2, not tradier
```

## Known follow-ups

1. Free IEX **symbol limit** (~30): alpaca-2 may show `degraded_reason=symbol limit exceeded` if seeded with 20+ toppers including warrants. Cap to top 10–15, drop `*W` warrants.
2. Desk-1 `alpaca:market` may go offline when desk-2 holds the live-data market socket (one active IEX sub per key family). Account stream on desk 1 should still be live for fills.
3. Historical Tradier code paths (`bridge/tradier.py`, old CF harness comments, dormant route helpers) can remain on disk but **must not register in supervisor** or topology.
4. Moomoo stream still has lagged hardcoded defaults if OpenD stale — separate issue; scanner-sync should overwrite.

## User-facing rule

If audits or dogfood still mention "Tradier 401" after this change, the running process is **stale code** — kill port 5000 and relaunch from `trading-system-overhaul-2026-07-23`.
