# Alpaca-Isolated Performance Review — 2026-08-16 Evidence

## Snapshot used (authoritative broker reads via Fib bridge on :5000)

**Alpaca-1 (hermes-trading)** — `GET /api/hermes/account` + `GET /api/hermes/holdings`
- equity 5911.81, cash 3469.26, BP 13877.04, last_equity 6011.65, dayPnL -99.84 (-1.66%)
- holdings value 2320.53, unrealized -6.60, 6 real (qty>0.001) + 8 dust (1e-09), unprotected 10
- LINKUSD 49.89 @9.439→9.359 -$3.97 -0.84% stop 9.297, ETHUSD 0.378→ -$2.14 -0.30%, UNIUSD 156→ -$1.41 -0.28%, BTCUSD 0.0072→ -$0.48 -0.10%, CRVUSD +$0.05 +6.28%, AAVEUSD +$1.35 +0.76%

**Alpaca-2 (hermes-trading-2)** — `GET /api/hermes/alpaca-2/account`
- equity 53217.87, cash 45658.25, BP 182633, last_equity 53340.27, dayPnL -122.40 (-0.23%)
- holdings value 7559.62, unrealized -32.31, 5 real +1 dust, unprotected 2
- LINKUSD 203 @9.436→ -$15.65 -0.82%, ETHUSD 1.82→ -$11.66 -0.34%, UNIUSD 492→ -$5.24 -0.32%, BTCUSD -$1.11 -0.24%

Combined unrealized -$38.91, market CLOSED (Sat), streams live except moomoo.

## Trade-history (authoritative, broker=alpaca, alpaca-activities pairing)

**Since 2026-08-14:** 599 closed, PnL -$126.72, W99/L456 WR 16.5% avg -$0.21/trade
**Last 48h Aug15-16:** 158 closed, PnL -$27.69, W60/L96 WR 38.0% (today 62, -$11.74 WR 32.3%)
**48h by symbol worst:** UNI -$6.88 (40, 55% WR +0.05%), AAVE -$4.91 (16, 38% WR -0.48%), AVAX -$4.53 (4, 0% WR -2.02%), CRV -$3.20 (13, 8% WR), XRP -$3.18 (0% WR), YFI -$3.09 (27% WR), LINK -$1.61 (54, 37% WR)
**Worst single:** LINK -$5.19 -1.29% 117m, UNI -$4.32 -1.03% 67m, UNI -$4.08 -0.78% 14m
**Best wins:** LINK +$16.16 +3.34% 50m, UNI +$7.58 +1.63% 167m — only 2 outliers offset the bleed.

**Ledger exit reasons 48h (63 exits):** rank_rotation 40 (63%), EOD_flatten 16, trail_stop 6 (9%), target 1 (1.5%).
**Hold distribution 48h:** <5m 0, 5-30m 32, 30-60m 9, 1-4h 63, >4h 54 — not scalping.
**Fills 48h:** crypto 126, equity 0 — scanner dead.

## Root cause

1. **Churn tax:** 63% exits are rank_rotation at |0.08-1.14%| spread. Avg loser -0.85% vs avg winner +0.8%, 38% WR → expectancy -0.22%/trade ×158 = -$27.69. Rank change fires even at -0.2% unrealized, paying 0.3-0.5% spread+fees each trip.
2. **No edge in crypto subset:** AVAX/XRP/GXAI 0% WR, LINK/UNI ~37-55% WR avgRet ~0% — coin flip. System re-enters same 4-5 coins (LINK 54 trades/48h) with 5x vol gate insufficient.
3. **Stops not driving:** Only 6 trail_stops, 1 target; 40 rotations ejects before stop. CRV/AAVE open have stop=null, others -1.45% tight in noise.
4. **Equity engine dead:** `moomoo:market state=error degraded_reason="OpenD subscribe failed: Unknown stock. AHT-G"`, `alpaca:market symbols=[AHT-G,AHT-H,AHT-I,DFSC]` junk. No real gappers → crypto fallback only. Cron germ-forward-test paused (502), honcho-dream skipped (drift). Fib runs crypto-only since Aug11.
5. **Ledger price bug:** ledger exit price = entry copy → 0% ret in ledger; real P&L in trade-history fills. Don't diagnose from ledger alone.

## Curl recipes (alpaca-isolated)

```bash
# Holdings isolated
curl -s http://127.0.0.1:5000/api/hermes/holdings | python -c "import json,sys;d=json.load(sys.stdin);[print(a['account'],a['totalValue'],a['totalUnrealized'],len([p for p in a['positions'] if p['qty']>0.001])) for a in d['accounts'] if 'alpaca' in a['account']]"

# Accounts
curl -s http://127.0.0.1:5000/api/hermes/account | python -m json.tool
curl -s http://127.0.0.1:5000/api/hermes/alpaca-2/account | python -m json.tool

# Alpaca-only closed trades
curl -s "http://127.0.0.1:5000/api/hermes/trade-history?broker=alpaca&start=2026-08-14" | python -c "import json,sys;d=json.load(sys.stdin);tr=[x for x in d['trades'] if x['pnl'] is not None];print(len(tr),sum(x['pnl'] for x in tr),sum(1 for x in tr if x['pnl']>0)/len(tr))"

# Exit reason breakdown (ledger)
python -c "import sqlite3;conn=sqlite3.connect(r'C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/state/trade_log/ledger.sqlite3');cur=conn.cursor();cur.execute('SELECT CASE WHEN reasoning LIKE \"rank_rotation%\" THEN \"rank_rotation\" WHEN reasoning LIKE \"trail_stop%\" THEN \"trail_stop\" WHEN reasoning LIKE \"EOD flatten%\" THEN \"EOD_flatten\" WHEN reasoning LIKE \"target%\" THEN \"target\" ELSE \"other\" END, COUNT(*) FROM ledger_events WHERE event_type=\"exit\" AND occurred_at>=\"2026-08-15\" GROUP BY 1');print(cur.fetchall())"

# Stream health (check AHT-G poisoning)
curl -s http://127.0.0.1:5000/api/health | python -c "import json,sys;d=json.load(sys.stdin);print(json.dumps(d['connections']['brokers']['streams'],indent=2))"
```

## Fix pointers

- Reseed rank from yfinance/TradingView top-10 live (not hardcoded AHT-*), cap 10, resubscribe every 60s.
- Gate rank_rotation: require min +0.5% unrealized or trail_stop hit first; or volatility-adjusted threshold >2× spread.
- Restore equity scan (fix moomoo OpenD unknown stock, verify via tcp connect not LISTENING).
- Promote trail_stop/target to primary exits (currently 9% vs 63% rotation).
- Add missing stops (CRV/AAVE) and verify via `GET /api/hermes/holdings` canRestStop.
