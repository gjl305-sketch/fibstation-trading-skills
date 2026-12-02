# Holdings Panel Empty — Guardian Adapters vs Display (2026-08-12)

## Diagnosis transcript

User reported: "fibstation performance, and ui component not displaying current
holdings."

Steps that isolated the bug (reuse this order):

1. Confirm the server is healthy: `curl /api/health` → `{"status":"ok"}`, port
   5000 LISTENING.
2. Pull the bridge positions route that the OTHER panels use:
   `curl /api/hermes/positions` → returned 8 live crypto positions (AAVEUSD,
   BTCUSD, CRVUSD, DOTUSD, ETHUSD, LINKUSD, SHIBUSD, SOLUSD). So the account
   genuinely holds positions.
3. Pull the holdings panel's own endpoint: `curl /api/hermes/holdings` →
   `{"status":"ok","accounts":[alpaca-1:[], alpaca-2:[], moomoo:[]], "errors":{}}`.
   Empty AND no errors → the adapters returned [] without raising.
4. `grep -n "positions" scripts/windows_fib_station_server.py` showed
   `/api/hermes/positions` is a bridge route (`bridge.get_alpaca_positions`)
   while `/api/hermes/holdings` is dispatched in `hermes_bridge_ext.py` →
   `get_holdings()`, which calls `stop_loss_guardian.build(account).positions()`.
5. Dump raw `/v2/positions` from the adapter and print per-position
   `qty_available` / `qty` / `asset_class` → all crypto, `asset_class='crypto'`,
   and `qty_available` is the **string** `"0"` for every position except one.
   That one survivor (SHIBUSD) had `qty_available="0.000000001"` — a truthy
   string — which is why exactly one row came back.

## Two independent root causes (both display-only)

**A. Asset-class filter.** `AlpacaAdapter.positions()` reads `asset_class` from
`p.get("asset_class") or "us_equity"` and skips anything not matching. Default
call (no arg) = `us_equity` → all crypto filtered out.

**B. String-truthiness of `qty_available`.** The line
`raw_qty = float(p.get("qty_available") or p.get("qty") or 0)` assumes Alpaca
"0" is falsy. It isn't — Alpaca sends quantities as **strings**, and `"0"` is a
truthy non-empty string. So the fallback `p.get("qty")` never runs and
`raw_qty = 0` for every position that has a resting order / no available qty.

**Moomoo**: `MoomooAdapter.positions()` sets
`qty = int(float(r.get("can_sell_qty") or 0))` and `continue`s on `qty <= 0`.
Moomoo paper reports `can_sell_qty=0.0` on its open SIMULATE positions, so all
rows dropped.

## The fix

Added `positions_all()` (display view) to both adapters; `get_holdings()`
prefers it via `hasattr`. The guardian-facing `positions()` is byte-identical.

```python
# AlpacaAdapter
def positions_all(self) -> list[Position]:
    raw = self._req("/v2/positions")
    if not isinstance(raw, list):
        raise RuntimeError(f"{self.name}: positions unavailable: {raw}")
    out = []
    for p in raw:
        raw_qty = float(p.get("qty") or 0)   # total held, NOT qty_available
        if raw_qty <= 0:
            continue
        out.append(Position(
            symbol=p["symbol"], qty=raw_qty,          # fractional kept
            avg_entry=float(p["avg_entry_price"]),
            last_price=float(p.get("current_price") or 0) or float(p["avg_entry_price"]),
        ))
    return out
```

```python
# MoomooAdapter
def positions_all(self) -> list[Position]:
    ret, data = self.ctx.position_list_query(trd_env=self.env)
    if ret != self._m.RET_OK:
        raise RuntimeError(f"moomoo positions unavailable: {data}")
    out = []
    for _, r in data.iterrows():
        held = float(r.get("qty") or 0)          # total held, NOT can_sell_qty
        if held <= 0:
            continue
        cost = float(r.get("cost_price") or 0)
        mv = float(r.get("market_val") or 0)
        out.append(Position(
            symbol=str(r["code"]), qty=held, avg_entry=cost,
            last_price=(mv / held) if held else cost,
        ))
    return out
```

```python
# get_holdings() in hermes_bridge_ext.py
iter_positions = (
    adapter.positions_all()
    if hasattr(adapter, "positions_all") else adapter.positions()
)
for p in iter_positions:
    ...
```

## Verified result

```
alpaca-1: 8 positions  totalValue=2466.84  totalUnrealized=14.86  unprotected=8
alpaca-2: 0            (genuinely flat — correct)
moomoo:   3 positions  totalValue=104115.77 totalUnrealized=-398.6
errors: {}
```

## Lesson for future sessions

`sweep()` (guardian) in `stop_loss_guardian.py` calls `adapter.positions()`
with the **equity** default and relies on its asset-class + sellable-qty gates —
changing `positions()` to "show everything" would disarm the guardian. Display
paths must get their own adapter method instead of loosening the guardian's.
Check the guardian test suite (`test_stop_loss_guardian.py`, all pass) as the
safety net that proves `positions()` semantics are preserved.
