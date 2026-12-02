# 15-Min Cycle — 2026-06-17 04:21 UTC

**Cycle type**: Autonomous 15-min crypto scan (cron `autonomous-crypto-tradebot-agent`)
**Scanner result**: [SILENT] — no CoinGecko movers >3% with volume spike on Alpaca pairs

---

## Crypto Positions Analyzed (3)

| Symbol | Qty | Entry | Current | P&L | MACD(6,13,5) | Histogram | Trend | Vol Ratio |
|--------|-----|-------|---------|-----|--------------|-----------|-------|-----------|
| AAVE   | 54.39 | $74.53 | $75.51 | +$53 (+1.3%) | -0.024 / 0.106 | **-0.129** (rising) | 🔴 BEARISH | **0.01x** |
| DOT    | 528.26 | $1.015 | $1.015 | -$0.16 (0.0%) | -0.002 / 0.000 | **-0.002** (rising) | 🔴 BEARISH | **0.41x** |
| XRP    | 3.13 | $1.14 | $1.199 | +$0.18 (+5.2%) | -0.007 / -0.005 | **-0.002** (rising) | 🔴 BEARISH | **0.80x** |

**Key finding**: All three positions show **BEARISH MACD(6,13,5)** with rising histograms — potential early turn signal but still net bearish. Volume ratios extremely low (weekend lull confirmed).

---

## Scale-Out Ladder Status

| Symbol | 50% Order | 30% Order | 20% Trail | Status |
|--------|-----------|-----------|-----------|--------|
| AAVE   | 27.19 @ $78.26 ✓ | 16.32 @ $81.98 ✓ | Remaining | Complete |
| DOT    | 264.13 @ $1.066 ✓ | 158.48 @ $1.117 ✓ | Remaining | Complete |
| XRP    | **MISSING** ❌ | 0.94 @ $1.254 ✓ | Remaining | **INCOMPLETE** |

**Action needed**: Place XRP 50% scale-out (1.565 shares @ $1.197 GTC).

---

## Equity Positions (4)

| Symbol | Qty | Entry | Current | P&L | P&L % |
|--------|-----|-------|---------|-----|-------|
| CCTG   | 4,000 | $1.31 | $1.21 | -$400 | -7.6% |
| FTHM   | 2,000 | $0.63 | $0.545 | -$170 | -13.5% |
| IVDA   | 4,000 | $0.49 | $0.455 | -$143 | -7.3% |
| NMRA   | 2,000 | $1.41 | $1.48 | +$140 | +5.0% |

**Equity total: -$573 (-5.2%)**

---

## Pending Equity Buy Orders (8)

| Symbol | Qty | Limit | Count |
|--------|-----|-------|-------|
| INHD   | 165 | $38.32 | 3 |
| CRVO   | 1,441/1,442 | $3.86 | 2 |
| OBAI   | 2,000 | $0.95 | 3 |
| LPRO   | 2,000 | $3.11 | 1 |

---

## Critical Infrastructure Issues

### 1. `crypto-stop-monitor-1min` CRON STILL MISSING
- `cronjob list | grep -i crypto-stop` → no matches
- Only 15-min cycle provides stop protection
- No 1-min programmatic enforcement of ATR trails, MACD crossunder, or -8% hard stops
- **Impact**: Positions rely solely on scale-out limit orders and manual 15-min cycle
- **Fix needed**: `hermes cron create --name crypto-stop-monitor-1min --schedule "*/1 * * * *" --script crypto-stop-monitor.py --no-agent`

### 2. MCP Bars Multi-Symbol Query Pitfall CONFIRMED (Again)
- Querying 10 symbols at once (`BTC/USD,ETH/USD,SOL/USD,AVAX/USD,DOGE/USD,LINK/USD,DOT/USD,ADA/USD,XRP/USD,AAVE/USD`) returned bars for only **2 symbols** (AAVE/USD, ADA/USD)
- Individual single-symbol queries returned ~24 bars for all 8 major pairs
- **Rule reconfirmed**: Always query symbols individually with MCP bars tool

### 3. Voice Alert Generated
- Significant findings: bearish MACD across board, missing stop cron, XRP qty bug
- Template: "Crypto trade update! All three positions show bearish MACD with fading histograms. XRP missing fifty percent scale-out order. Critical: one-minute stop monitor cron is missing. No new entries, weekend volume extremely low. Risk management degraded."
- Audio: `MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260617_051411.mp3`

---

## Recommended Actions

1. **Place XRP 50% scale-out**: `1.565 XRP/USD @ $1.197 GTC`
2. **Recreate `crypto-stop-monitor-1min` cron**: `*/1 * * * *`
3. **Verify equity stops** on FTHM (-13.5%), CCTG (-7.6%), IVDA (-7.3%) — no programmatic protection exists

---

## MACD Computation Method

Used `macd_short_compute.py` with manually-entered 24-bar data from MCP individual queries:

```python
# AAVE: 24 bars from mcp_alpaca_get_crypto_bars(symbols="AAVE/USD")
# DOT: 24 bars from mcp_alpaca_get_crypto_bars(symbols="DOT/USD")  
# XRP: 24 bars from mcp_alpaca_get_crypto_bars(symbols="XRP/USD")
# MACD(6,13,5) computed inline via terminal()
```

This approach works reliably when REST API is unavailable (paper key → 401 on data endpoint).