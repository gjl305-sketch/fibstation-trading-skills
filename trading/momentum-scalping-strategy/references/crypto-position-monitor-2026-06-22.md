# Crypto Position Monitoring Pattern

## Date: 2026-06-22

## Context
Position monitoring across both equity and crypto positions requires different approaches due to:
- Crypto runs 24/7 vs equity intraday hours
- Different stop-loss thresholds (-5% for crypto vs -3.5% for equities)
- CoinGecko as a fallback price oracle when Alpaca snapshots unavailable

## Monitoring Scan Results

### Hot Signals Detected
| Symbol | 1h Change | 24h Change | Price | Volume | Score |
|--------|-----------|------------|-------|--------|-------|
| BTW | +4.79% | +24.87% | $0.12 | $61M | 50 |

### Tradeability Check
- **BTW/USD**: Alpaca returns empty snapshots — NOT available on Alpaca crypto exchange
- **Action**: Informational signal only, no order execution possible

### Position Status
| Symbol | Entry | Current | P&L | Stop Status |
|--------|-------|---------|-----|-------------|
| AAVEUSD | $74.61 | $76.56 | +2.44% | Safe |
| DOTUSD | $1.02 | $0.97 | -4.42% | Approaching |
| XRPUSD | $1.14 | $1.16 | +1.73% | Safe |

## Key Observations

### 1. DOT/USD Near Stop Threshold
- Position at -4.42% (entry $1.0153, current ~$0.97)
- Approaching -5% hard stop for crypto positions
- No stop orders currently active on positioned crypto assets
- Scale-out orders are limit sells only, not protective stops

### 2. CoinGecko Price Verification
When Alpaca snapshot tools return limited data, CoinGecko API provides reliable price checks:

```python
# Symbol mapping for price verification
COIN_IDS = {
    'DOTUSD': 'polkadot',
    'AAVEUSD': 'aave',
    'XRPUSD': 'ripple'
}

# Check price and calculate P&L
url = f'https://api.coingecko.com/api/v3/simple/price'
params = f'?ids={COIN_IDS[symbol]}&vs_currencies=usd'
price = json.loads(urllib.request.urlopen(url + params).read())[COIN_IDS[symbol]]['usd']
pl_pct = (price - entry) / entry * 100
```

### 3. Hot Signal Validation Flow
For any detected hot signal:
1. Fetch CoinGecko data (or TradingView for equities)
2. Check threshold: ≥3% 1h AND vol/mcap ≥0.05
3. **Verify Alpaca availability** via snapshot endpoint
4. If no Alpaca snapshot, mark as informational-only
5. Do NOT attempt order placement on unavailable pairs

## Risk Management Notes

- DOT/USD requires immediate stop-loss placement if not already active
- -5% crypto stop threshold is the hard floor
- Consider trailing stops for positions approaching profit zones
- Always verify price feed redundancy for critical monitoring

## Session Actions Taken
- Verified DOT position near stop via CoinGecko bridge
- Identified BTW hot signal (informational only)
- Confirmed all positioned crypto assets have scale-out plans