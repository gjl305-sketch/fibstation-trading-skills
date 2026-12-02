# Fill Detection — 3-Path Architecture (2026-07-31)

## The Problem

The scalper places orders but never detects fills. The reconcile step checks a local `trade_ledger.jsonl` file. If the fill isn't logged there, the position gets dropped with "tracked but not held and no confirmed fill -- dropping". No stop-ever placed.

**Root cause**: `get_positions()` returns a **list** of dicts, but the reconcile code treated it as a dict keyed by symbol:
```python
# BROKEN: sym in alpaca_positions checks if string is in list of dicts → always False
if sym in alpaca_positions and alpaca_positions[sym]["qty"] > 0:
```

## The Solution: 3 Fill Detection Paths

All three must be implemented. Each catches fills the other two might miss.

### Path 1: Fib Station Account WS → Shared Ledger File

**Where**: `scripts/windows_fib_station_server.py` → `_record_broker_event()`

**How**: When `AlpacaAccountStreamAdapter` receives a `trade_updates` fill event, `_record_broker_event` writes the fill to `trade_ledger.jsonl` in 3 locations:
- `PROJECT_ROOT / "logs" / "trade_ledger.jsonl"`
- `SCRIPTS_DIR / "logs" / "trade_ledger.jsonl"`
- `HERMES_ROOT / "scripts" / "logs" / "trade_ledger.jsonl"`

**Code** (appended to `_record_broker_event` after the event.broker == "alpaca" fill block):
```python
if event.broker == "alpaca" and event.event_type in {"fill", "partial_fill"}:
    try:
        price = event.price or 0
        qty = event.quantity or 1
        order_id = event.broker_event_id or ""
        for ledger_path in [
            PROJECT_ROOT / "logs" / "trade_ledger.jsonl",
            SCRIPTS_DIR / "logs" / "trade_ledger.jsonl",
            HERMES_ROOT / "scripts" / "logs" / "trade_ledger.jsonl",
        ]:
            try:
                ledger_path.parent.mkdir(parents=True, exist_ok=True)
                with open(ledger_path, "a") as lf:
                    lf.write(json.dumps({
                        "ts": datetime.now(timezone.utc).isoformat(),
                        "symbol": event.symbol or "",
                        "side": event.side or "buy",
                        "qty": qty,
                        "price": float(price),
                        "order_id": order_id,
                        "broker": "alpaca",
                        "source": "fib-station-ws",
                    }) + "\n")
            except Exception:
                pass
    except Exception:
        pass
```

**Trigger**: Fills come in via `AlpacaAccountStreamAdapter` (paper account WS on `wss://paper-api.alpaca.markets/stream`). Fib Station must be running.

### Path 2: Alpaca Account WS Thread (in the Scalper Itself)

**Where**: `scripts/ruthless-momentum-scalper.py` → `_alpaca_account_ws_thread()` + `start_alpaca_ws_listener()`

**How**: A background daemon thread connects to `wss://paper-api.alpaca.markets/stream`, authenticates, subscribes to `trade_updates`, and logs fills to the same `trade_ledger.jsonl` in real-time.

**Pattern**:
```python
_ALPACA_WS_STOP = threading.Event()
_ALPACA_WS_STARTED = False

def _alpaca_account_ws_thread(api_key: str, secret_key: str) -> None:
    global _ALPACA_WS_STARTED
    _ALPACA_WS_STARTED = True
    ws_url = "wss://paper-api.alpaca.markets/stream"
    # authenticate → listen on trade_updates → on "fill" + "buy" → log_fill()
    # Also adopt entry price for tracked positions in state.json
    # Reconnect on error with 5s delay

def start_alpaca_ws_listener(api_key: str = "", secret_key: str = "") -> None:
    # Idempotent — only starts once
    if _ALPACA_WS_STARTED:
        return
    t = threading.Thread(target=_alpaca_account_ws_thread, ...)
    t.start()
```

**Called at top of `execute_cycle()`**:
```python
def execute_cycle():
    global SCAN_ID
    SCAN_ID = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    start_alpaca_ws_listener(ALPACA_API_KEY, ALPACA_SECRET_KEY)  # starts once
```

### Path 3: REST Poll Fallback (in Reconcile)

**Where**: `scripts/ruthless-momentum-scalper.py` → reconcile block

**How**: When the local ledger has no fills for tracked order IDs, query Alpaca for closed orders and check if any filled:

```python
fills = ledger_fills_for(pos_info.get("our_order_ids", []))
if not fills:
    all_orders = get_orders(ALPACA_API_KEY, ALPACA_SECRET_KEY, "closed")
    for o in all_orders:
        if o.get("symbol") == sym and o.get("status") == "filled" and o.get("side") == "buy":
            oid = o.get("id", "")
            if oid and oid in pos_info.get("our_order_ids", []):
                fill_price = float(o.get("filled_avg_price", 0) or 0)
                fill_qty = int(o.get("filled_qty", 0) or 0)
                if fill_price > 0 and fill_qty > 0:
                    log_fill(sym, "buy", fill_qty, fill_price, oid, "alpaca")
                    fills[oid] = {"side": "buy", "price": fill_price, "qty": fill_qty}
```

## The `get_positions()` List Trap

```python
# Broken: get_positions() returns a list, but code treats it as dict
alpaca_positions = get_positions(...)  # ret[0]rns [{"symbol":"CYCU","qty":103119}, ...]
if sym in alpaca_positions:  # Always False — string vs list of dicts
```

**Fix**: Convert list to dict at the assignment point:
```python
raw_positions = get_positions(...)
if isinstance(raw_positions, list):
    alpaca_positions = {p["symbol"]: p for p in raw_positions if isinstance(p, dict)}
elif isinstance(raw_positions, dict):
    alpaca_positions = raw_positions
else:
    alpaca_positions = {}
```

## Missing Constant → NameError

**Symptom**: `moomoo-ruthless-scalper.py` crashes with `NameError: name 'HARD_PROFIT_TARGET' is not defined`

**Root cause**: `HARD_PROFIT_TARGET` was referenced in `compute_levels()` and `assert` statements but never defined. A previous patch inadvertently removed the definition.

**Fix**: Add the missing constant:
```python
HARD_PROFIT_TARGET = 0.30  # fraction — full exit at entry * (1 + HARD_PROFIT_TARGET)
```

**Verification**: `python -c "compile(open(path).read(), path, 'exec')"` must succeed.

## Ledger File Format

Each line in `trade_ledger.jsonl`:
```json
{
  "ts": "2026-07-31T12:00:00.000000+00:00",
  "symbol": "CYCU",
  "side": "buy",
  "qty": 5589,
  "price": 2.58,
  "order_id": "d9696a06-a6f0-483e-b6e0-d18d8eb8ef70",
  "broker": "alpaca",
  "source": "fib-station-ws"  // or "direct-ws" or "rest-poll"
}
```

## Verification

After implementing all 3 paths:
1. Place a buy order via the scalper
2. Wait for fill
3. Check `trade_ledger.jsonl` contains a fill entry with `source: "fib-station-ws"`, `"direct-ws"`, or `"rest-poll"`
4. Run next scalper cycle → position should have `entry_confirmed: True` and stop levels computed