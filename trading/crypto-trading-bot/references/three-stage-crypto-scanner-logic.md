# Three-Stage Crypto Scanner Logic (crypto-trading-bot-scanner.py)

## Overview
The `crypto-trading-bot-scanner.py` script implements a three-stage filter for crypto momentum scalping. This document captures the filter logic and diagnostic findings from the 2026-06-24 session.

## Filter Stages

### Stage 1: Volume Spike (Primary)
```python
def check_volume_spike(bars):
    # Average hourly volume from all bars (24h worth)
    avg_vol = sum(b["v"] for b in bars) / len(bars)
    # Last 3 bars volume
    recent_vol = sum(b["v"] for b in bars[-3:])
    recent_avg = recent_vol / 3
    ratio = recent_avg / avg_vol
    return ratio > 1.5, ratio
```
**Threshold**: Recent 3-bar average volume > 1.5x overall average
**Data source**: Alpaca `data.alpaca.markets/v1beta3/crypto/us/bars` (1Hour timeframe)

### Stage 2: Momentum (Secondary)
```python
def check_momentum(bars):
    # RSI(14) on last 15 closes
    # Momentum: last close vs 3 bars ago
    momentum = (closes[-1] - closes[-4]) / closes[-4] * 100
    bullish = momentum > 0.3 and rsi < 70
    return bullish, momentum, rsi
```
**Thresholds**: 
- Momentum > 0.3% (price up over 3 hours)
- RSI < 70 (not overbought)

### Stage 3: MACD Confirmation
```python
def compute_macd(prices):
    # EMA(12) - EMA(26) = MACD line
    # EMA(9) of MACD = Signal line
    # Bullish: MACD > Signal
```
**Threshold**: MACD line > Signal line (bullish crossover)
**Minimum bars**: 30 (need 26 for slow EMA + 9 for signal smoothing)

## Alpaca-Supported Crypto Pairs (12 total)
| Symbol | Pair | Tradable on Alpaca |
|--------|------|-------------------|
| BTC | BTC/USD | ✅ |
| USDC | USDC/USD | ✅ |
| ETH | ETH/USD | ✅ |
| SOL | SOL/USD | ✅ |
| XRP | XRP/USD | ✅ |
| DOGE | DOGE/USD | ✅ |
| ADA | ADA/USD | ✅ |
| AVAX | AVAX/USD | ✅ |
| LINK | LINK/USD | ✅ |
| UNI | UNI/USD | ✅ |
| AAVE | AAVE/USD | ✅ |
| DOT | DOT/USD | ✅ |

## Diagnostic Findings (2026-06-24)

### Weekend Data Limitation
- Alpaca 1Hour bars only return ~30 bars on weekend (Fri-Sun reduced trading)
- Need `start` parameter 4 days back to guarantee 50 bars for MACD
- Script uses: `start = (datetime.now(timezone.utc) - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")`

### Stage Results for All 12 Pairs
| Pair | Bars | Vol Spike | Momentum | MACD | Result |
|------|------|-----------|----------|------|--------|
| BTC/USD | 30 | 0.5x ❌ | 0.2% ❌ | False | Failed Stage 1 |
| USDC/USD | 30 | 0.2x ❌ | 0.0% ❌ | False | Failed Stage 1 |
| ETH/USD | 30 | 0.8x ❌ | -0.2% ❌ | False | Failed Stage 1 |
| SOL/USD | 30 | 0.9x ❌ | 0.1% ❌ | True | Failed Stage 1 |
| XRP/USD | 30 | 0.1x ❌ | -0.2% ❌ | False | Failed Stage 1 |
| **DOGE/USD** | 30 | **1.8x ✅** | -0.1% ❌ | False | Failed Stage 2 |
| ADA/USD | 30 | 0.1x ❌ | -0.1% ❌ | False | Failed Stage 1 |
| AVAX/USD | 30 | 0.2x ❌ | -0.4% ❌ | False | Failed Stage 1 |
| **LINK/USD** | 30 | **3.1x ✅** | -0.1% ❌ | True | Failed Stage 2 |
| **UNI/USD** | 30 | 0.7x ❌ | **1.1% ✅** | True | Failed Stage 1 |
| AAVE/USD | 30 | 0.0x ❌ | -1.1% ❌ | False | Failed Stage 1 |
| DOT/USD | 30 | 1.2x ❌ | -0.2% ❌ | False | Failed Stage 1 |

### Key Insight
- **DOGE** and **LINK** passed Stage 1 (volume spike) but failed Stage 2 (momentum negative)
- **UNI** passed Stage 2 (momentum positive) and Stage 3 (MACD bullish) but failed Stage 1 (volume)
- **No pair passed all three stages** → Scanner correctly returns `[SILENT]`

## Debugging Pattern
When scanner returns `[SILENT]`, run diagnostic to see stage breakdown:
```bash
cd /c/Users/germi/AppData/Local/hermes/scripts
python crypto-scanner-diagnostic.py
```
Or use the inline pattern from `debug_scan.py` to trace each filter stage.

## CoinGecko Pre-Filter
Before Alpaca API calls, script filters CoinGecko top 50:
```python
if vol < 5_000_000 or price < 0.01:
    continue  # Skip low-volume / penny coins
```
Only Alpaca-supported symbols proceed to OHLC fetch.

## Order Placement Logic
If all 3 stages pass:
1. Check existing positions (skip if held)
2. Check open orders (skip if exists)
3. Place market buy (3% equity per position)
4. Place stop-loss at -5% (market sell when triggered)
5. Place take-profit at +3% (limit sell)

## Cron Execution
- Script designed for cron mode (no `execute_code` tool)
- Uses only Python stdlib (`urllib`, `json`, `datetime`)
- Cache CoinGecko responses for 60s via `coingecko_cache.py`
- Returns `[SILENT]` when no candidates to avoid alert fatigue