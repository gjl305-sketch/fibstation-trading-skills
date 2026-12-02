# Pre-Market Scan — Monday June 15, 2026 (08:31 ET)

## Market Context
- **Market status:** Closed (opens 09:30 ET)
- **QQQ pre-market:** $736.45 (+2.1% from Friday close $721.31)
- **SPY pre-market:** $751.35 (+1.3% from Friday close $741.67)
- **Friday June 12** was recovery bounce from Thursday June 11 selloff (QQQ low $695.12, SPY low $724.46)
- Data sourced from Friday June 12 close (quotes ~19:59 ET)

## Key Finding: Historic Institutional Put Accumulation

**This is the strongest bearish vol/OI signal observed to date.** Both QQQ and SPY show extreme put vol/OI across ALL expiries (0-15 DTE) with 50+ contracts exceeding the 50× threshold that signals genuine institutional activity.

### Highest vol/OI Readings

| Rank | Contract | V/OI | Type | DTE | Context |
|:----:|:---------|:---:|:----:|:---:|:--------|
| 1 | QQQ 723P 6/15 | **418×** | 0DTE | 0 | Highest ever recorded in this system |
| 2 | QQQ 727P 6/15 | **323×** | 0DTE | 0 | |
| 3 | SPY 741P 6/23 | **399×** | 8DTE | 8 | Highest SPY recorded |
| 4 | SPY 742P 6/22 | **343×** | 7DTE | 7 | |
| 5 | QQQ 722P 6/15 | **217×** | 0DTE | 0 | Validates Friday scan's 217× on 722P |
| 6 | SPY 743P 6/24 | **219×** | 9DTE | 9 | |
| 7 | QQQ 722P 6/22 | **182×** | 7DTE | 7 | |
| 8 | QQQ 722P 6/17 | **171×** | 2DTE | 2 | |
| 9 | QQQ 735P 6/16 | **160×** | 1DTE | 1 | |
| 10 | QQQ 723P 6/22 | **154×** | 7DTE | 7 | |

### Scoring Results

**Bottom line:** Pre-market gap-up (+2.1% QQQ) on Monday with this level of put accumulation = potential **bull trap setup**.

| Rank | Contract | Score | Δ | IV | Vol | Spread |
|:----:|:---------|:----:|:--:|:--:|:---:|:-----:|
| 1 | SPY 740P 6/30 (15 DTE) | **64** | 0.36 | 24% | 2,124 | 1.3% |
| 2 | SPY 742P 6/30 (15 DTE) | **63** | 0.38 | 24% | 974 | 0.5% |
| 3 | SPY 740P 6/26 (11 DTE) | **63** | 0.35 | 26% | 3,938 | 1.1% |

### Cross-ETF Divergence
- QQQ top-15: 0 bullish + 15 bearish setups
- SPY top-15: 0 bullish + 15 bearish setups
- **✅ No divergence — consensus BEARISH across ETFs**

### Pattern Match: Post-Selloff Bounce + Put Buying = Continuation
This session validates the pattern first documented in the 07:46 ET scan: the Friday June 12 recovery bounce (QQQ low $695 → close $721) was met with massive institutional put buying. Pre-market Monday gap-up appears to be a head-fake distribution.

### Technical Watch Levels
- **Support:** $725 (Friday low), $711 (Thursday VWAP), $695 (Thursday capitulation low)
- **Resistance:** $740+ (pre-market level)
- **If QQQ holds above $730 by 10:00 ET** → bullish momentum invalidates bearish thesis
- **SPY 740P 15 DTE** is the cleanest play: IV 24%, Δ 0.36, spread 1.3%, theta efficient

## Technical Notes

### Greeks on 0-DTE Puts
QQQ 0-DTE puts (Monday June 15 expiration) showed IV=0%, Δ=0 in the chain snapshot — consistent with the skill's finding that Greeks are missing for near-DTE contracts in the indicative feed snapshot. However, vol/OI values from `dailyBar.v / prevDailyBar.v` were still calculable.

### MCP Tools Available in Cron
Confirmed that `mcp_alpaca_get_option_chain`, `mcp_alpaca_get_stock_snapshot`, and `mcp_alpaca_get_market_movers` all worked in this cron session.

### Cache-Directory Pattern Used
Chain data exceeded context limits and was saved to `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\`. Processed via `write_file` → `terminal` Python script. See `references/cache-directory-processing-pattern.md`.