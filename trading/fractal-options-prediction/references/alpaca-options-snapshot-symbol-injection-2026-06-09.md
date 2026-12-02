# Alpaca Options Snapshot Symbol Injection — 2026-06-09

## Issue
`scan_options.py` fetched 1,072 QQQ/SPY option snapshots from Alpaca REST `/v1beta1/options/snapshots`, but the first scoring pass reported `0 qualified`.

Root cause: REST snapshot objects were keyed by OCC symbol in the response map, but individual snapshot dictionaries did not include `symbol`. The scanner's `score_contract()` parsed `contract_data['symbol']`; without that field it returned `(0, [], {})`.

## Fix
Inject the symbol before scoring:

```python
for sym, snapshot in result['snapshots'].items():
    snapshot['symbol'] = sym
    all_snapshots[sym] = snapshot
```

After this fix, the live scan produced ranked QQQ 1DTE put setups with IV around 40%, delta 0.36–0.43, and tight spreads.

## Intraday Change Fallback
Alpaca daily bars returned only the current session bar in the cron context, so previous-close change could not be computed from `/v2/stocks/bars?limit=2`. For directional alignment, use the current bar's open-to-current-close move:

```python
change_pct = ((bar['c'] - bar['o']) / bar['o']) * 100
```

This produced QQQ -2.60% and SPY -1.22% intraday context for the 2026-06-09 14:37 ET scan.

## Momentum Underlying Check
A TradingView high-momentum pass was used to check whether any gapper/breakout symbols outranked QQQ/SPY:

- Many microcap top gainers/losers had no Alpaca listed options.
- Among larger movers with options, WGS, W, and AAOI appeared, but their spreads/IV profiles did not outrank QQQ's 1DTE put flow.
- QQQ remained the top actionable setup because it combined high volume/OI, 39–41% IV, 0.36–0.43 delta, and ~1–2% spreads.
