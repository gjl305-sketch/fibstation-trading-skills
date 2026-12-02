# Alpaca Options Morning Scan — 2026-06-09 06:25 ET

## Scan Summary
- **Time**: 2026-06-09 06:25 ET (pre-market / early morning)
- **Symbols Scanned**: QQQ, SPY, top 15 market movers from Alpaca
- **Focus**: 0-14 DTE equity options for momentum plays

## Market Context
| Metric | QQQ | SPY |
|--------|-----|-----|
| Price | $715.53 | $739.24 |
| Daily Change | +1.5% vs Fri close (705.38) | +0.24% vs Fri close (737.45) |
| Volume | 1.08M | 1.71M |
| VWAP | $718.12 | $741.67 |

## Key Finding: Greeks/IV Availability Confirmed for 3+ DTE
- **0-2 DTE contracts**: 100% missing IV/Greeks in chain snapshot (indicative feed) — **snapshot tool REQUIRED**
- **3+ DTE contracts**: Greeks/IV present in chain snapshot (validated on page 2 of QQQ chain)
- **Snapshot tool fallback**: Works perfectly for retrieving missing Greeks/IV on near-term expiries

## Top 3 Actionable Setups

### 1. QQQ 730C — 3DTE (Jun 13) — PRIMARY
- **Delta**: 0.293 ✅ (ideal 0.15-0.40 range)
- **IV**: 21.3% ✅ (good for directional buy)
- **Volume**: 19,426 (excellent liquidity)
- **Spread**: 3.8% (acceptable)
- **Theta/$1 premium**: $0.28 (efficient)
- **OTM**: 2.0%
- **Score**: 59/70
- **Trade**: Buy $2.55 mid → Target +25-50% ($3.19-3.83) → Stop -50% ($1.28) → Max hold Thu close

### 2. QQQ 732C — 2DTE (Jun 11) — SCALP
- **Delta**: 0.201
- **IV**: 21.6%
- **Volume**: 7,825
- **Spread**: 2.3% ✅ (tightest in scan)
- **Theta/$1 premium**: $0.65 (aggressive — 1DTE behavior)
- **Score**: 59/70
- **Trade**: Buy $1.29 mid → Target +30-50% → **Must exit Tue 3:30 PM ET**

### 3. QQQ 725C — 3DTE (Jun 13) — LEVERAGE
- **Delta**: 0.423 (higher directional beta)
- **IV**: 20.9%
- **Volume**: 10,822
- **Spread**: 3.1%
- **Theta/$1 premium**: $0.22 (most efficient)
- **OTM**: 1.3%
- **Score**: 56/70
- **Trade**: Buy $4.19 mid → Target +25% ($5.24) → Stop -50% ($2.10)

## SPY Setups — AVOID
- Only 1DTE available with IV 14-16% (cycle lows)
- Theta/$1 premium: $0.56-$1.31 (brutal decay)
- No favorable risk/reward for directional plays

## Key Divergence Pattern
**QQQ bullish 2-3DTE calls** vs **SPY bearish 1DTE puts** = rotational bullish bias on NASDAQ
- QQQ: Heavy call volume at 720-730 strikes (2-3 DTE)
- SPY: Extreme put hedging at 720P (99× vol/OI), 739-745P (1DTE)
- Interpretation: Money rotating into tech/NASDAQ, hedging in SPY

## New Options Scoring Methodology (7-Factor)
Developed and validated in this session:

| Factor | Weight | Scoring Logic |
|--------|--------|---------------|
| Delta Quality | 0-10 | 0.15-0.40=10, 0.40-0.55=7, 0.10-0.15=5, else=2 |
| IV Reasonableness | 0-10 | 20-35%=10, 15-20%=7, 35-45%=5, else=3 |
| Volume (log scale) | 0-10 | min(10, log10(vol)×2.5) |
| Spread Tightness | 0-10 | ≤2%=10, ≤5%=7, ≤10%=4, else=1 |
| Theta Efficiency | 0-10 | θ/$ ≤0.05=10, ≤0.10=7, ≤0.15=4, else=2 |
| DTE Sweet Spot | 0-10 | 2-5=10, 1or6=6, else=3 |
| OTM Distance | 0-10 | 0.5-3%=10, <0.5%=5, 3-5%=7, else=3 |

**Max Score**: 70
**Threshold for action**: ≥55

## Scan Workflow Used
```python
# 1. Market movers for momentum underlyings
movers = mcp_alpaca_get_market_movers(market_type="stocks", top=15)

# 2. Underlying snapshots for QQQ/SPY
snapshot = mcp_alpaca_get_stock_snapshot(symbols="QQQ,SPY")

# 3. Option chains (2 pages for QQQ, 1 for SPY)
#    - Handle double-encoded JSON: json.loads(chain)['result'] → json.loads()
#    - Pagination via next_page_token

# 4. Parse all contracts, filter 0-14 DTE
#    - Detect missing IV/Greeks (iv is None or delta == 0)

# 5. Batch snapshot call for contracts needing Greeks/IV
#    - mcp_alpaca_get_option_snapshot(symbols=[...])

# 6. Score all candidates with 7-factor model
# 7. Output top 3 with trade plans
```

## Data Files
- QQQ chain page 1: `C:/Users/germi/AppData/Local/hermes/cache/terminal/hermes-results/chatcmpl-tool-92b5b51b1a812d22.txt`
- QQQ chain page 2: `C:/Users/germi/AppData/Local/hermes/cache/terminal/hermes-results/chatcmpl-tool-9e8433bbf7053382.txt`
- SPY chain: `C:/Users/germi/AppData/Local/hermes/cache/terminal/hermes-results/chatcmpl-tool-97399f2c119141a1.txt`
- QQQ snapshots (14 contracts): `mcp_alpaca_get_option_snapshot` result in conversation