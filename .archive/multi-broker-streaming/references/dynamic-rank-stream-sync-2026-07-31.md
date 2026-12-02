# Dynamic Rank → Stream Sync (2026-07-31)

User rule: **no hardcoded mega-caps** on Moomoo/Alpaca stream seeds.

## Wrong (removed)
```python
env.get("FIB_MOOMOO_STREAM_SYMBOLS", "SPY,QQQ,AAPL,TSLA")
```

## Right (Fib Station `windows_fib_station_server.py`)
1. Resolve symbols from `bridge.get_pre_market_rank()` / scanner / `logs/last_premarket_rank.json`
2. Alpaca: `_MARKET_STREAM.subscribe(syms, asset_class="stocks", channels=("trades","quotes","bars"))`
3. Moomoo: `_STREAM_SUPERVISOR.subscribe("moomoo", "market", {"symbols": syms, "channels": ("quote","bar","ticker","orderbook")})`
4. Refresh every ~60s on a daemon thread
5. Empty env seed is OK; rank fill is required before quotes matter

## Verify
```bash
curl -s http://127.0.0.1:5000/api/streams/status
# Expect CYCU/NUWE/PN-class movers on alpaca:market + moomoo:market
# Not only SPY/QQQ/AAPL/TSLA when rank is populated
```

Alpaca free feed may show `degraded_reason: symbol limit exceeded` if N is too large — cap ~top 20 from rank.