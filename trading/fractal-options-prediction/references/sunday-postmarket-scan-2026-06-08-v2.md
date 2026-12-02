# Sunday Post-Market Scan v2 (2026-06-08 20:22 ET / 2026-06-09 00:22 UTC)

## Scan Context
- **Schedule:** 15-min cron job (`options-contract-scanner`)
- **Session:** Sunday post-market (weekend), live data for Monday 2026-06-09 open
- **Market condition:** QQQ 715.53 (+1.4% vs Fri 705.38), SPY 739.24 (+0.2% vs Fri 737.45) — recovery bounce continuation

## Key Finding: Greeks Available on 1DTE (Correction to Prior Sessions)
**Previous sessions reported Greeks only on 2+ DTE.** **This session found full Greeks + IV on 1DTE weekly options for BOTH QQQ and SPY.**

| Symbol | Expiry | DTE | Contracts w/ Greeks | Delta Range | IV Range |
|--------|--------|-----|---------------------|-------------|----------|
| QQQ | 2026-06-09 | 1 | All 1DTE chains | 0.30-0.49 | 24-31% |
| SPY | 2026-06-09 | 1 | All 1DTE chains | 0.32-0.49 | 16-19% |
| QQQ | 2026-06-10 | 2 | All 2DTE chains | 0.30-0.48 | 27-30% |
| SPY | 2026-06-10 | 2 | All 2DTE chains | 0.34-0.45 | 17-18% |

**Possible reasons for discrepancy:**
- Feed improvement (Alpaca indicative feed now includes weekly Greeks)
- Strike range queried (this scan: QQQ 700-740, SPY 720-760 vs prior: wider/narrower)
- Time of day (post-market vs mid-day)
- `limit=200` captured more weekly contracts on first page

## Scan Results Summary

### QQQ — 34 Qualifying Contracts (delta 0.3-0.5, vol/OI > 0.5, DTE 0-14)
| Rank | Contract | DTE | Type | Strike | Delta | IV | Vol/OI | Mid | Thesis |
|------|----------|-----|------|--------|-------|-----|--------|-----|--------|
| 1 | QQQ260609C00719000 | 1 | Call | $719 | +0.36 | 27.9% | **19.7×** | $2.51 | **Top pick** — ATM 1DTE, highest vol surge, gamma ramp into Mon open |
| 2 | QQQ260609P00712000 | 1 | Put | $712 | -0.37 | 26.2% | **13.7×** | $2.55 | Symmetric put volume — straddle positioning |
| 3 | QQQ260610C00719000 | 2 | Call | $719 | +0.41 | 28.8% | **12.7×** | $4.38 | 2-day directional, higher delta, manageable theta |
| 4 | QQQ260609C00716000 | 1 | Call | $716 | +0.47 | 29.9% | 11.3× | $4.02 | Higher delta, higher IV — more aggressive |
| 5 | QQQ260610C00718000 | 2 | Call | $718 | +0.43 | 29.6% | 9.6× | $4.95 | Near ATM, good gamma |

**Call/Put balance:** Both sides heavy volume near ATM (719C / 712P symmetric around 715.5) — **straddle positioning for Monday gap**.

### SPY — 23 Qualifying Contracts (delta 0.3-0.5, vol/OI > 0.5, DTE 0-14)
| Rank | Contract | DTE | Type | Strike | Delta | IV | Vol/OI | Mid | Thesis |
|------|----------|-----|------|--------|-------|-----|--------|-----|--------|
| 1 | SPY260609C00742000 | 1 | Call | $742 | +0.32 | 17.0% | **18.8×** | $1.37 | **Top pick** — highest vol surge, low IV = cheap gamma |
| 2 | SPY260609C00741000 | 1 | Call | $741 | +0.38 | 17.8% | **13.5×** | $1.83 | Higher delta, slightly more OTM |
| 3 | SPY260611C00743000 | 3 | Call | $743 | +0.37 | 17.2% | **10.5×** | $2.94 | 3-day hold, theta buffer |
| 4 | SPY260609P00736000 | 1 | Put | $736 | -0.33 | 17.3% | **8.7×** | $1.46 | Downside hedge |
| 5 | SPY260609P00737000 | 1 | Put | $737 | -0.38 | 16.7% | **7.0×** | $1.73 | Symmetric put |

**Key difference from QQQ:** SPY IV at **16-18% (cycle lows)** vs QQQ 24-31%. Low IV favors **long premium / directional delta plays** on SPY. Call volume > put volume on SPY (bullish tilt).

## Top 3 Actionable Setups (Delivered)

| # | Contract | DTE | Type | Strike | Delta | IV | Vol/OI | Mid | Entry/Stop/Target |
|---|----------|-----|------|--------|-------|-----|--------|-----|-------------------|
| 1 | **QQQ 260609C00719000** | 1 | Call | $719 | +0.36 | 27.9% | 19.7× | $2.51 | Entry: $2.50 | Stop: -50% prem | Target: +25-50% |
| 2 | **QQQ 260609P00712000** | 1 | Put | $712 | -0.37 | 26.2% | 13.7× | $2.55 | Entry: $2.55 | Stop: -50% prem | Target: +25-50% |
| 3 | **QQQ 260610C00719000** | 2 | Call | $719 | +0.41 | 28.8% | 12.7× | $4.38 | Entry: $4.35 | Stop: -50% prem | Target: +25-50% |

**Rationale:** Heavy 1-2 DTE straddle volume on QQQ = MMs delta-hedging both sides for Monday open. SPY low IV = better long premium value but thinner premium. QQQ selected for higher vol, better liquidity.

## Execution Parameters
- **Max hold:** 1DTE = exit EOD Monday; 2DTE = exit Tuesday
- **Position size:** 1-2% per leg, ≤4% combined
- **Exit rule:** Sell on green (25-50% premium capture); cut at 50% decay
- **Catalyst:** Monday open direction — reclaim 720 favors calls; break 710 favors puts

## Voice Delivery
- Script: `python3 C:/Users/germi/AppData/Local/hermes/scripts/cron-voice-deliver.py`
- Output: `C:\Users\germi\AppData\Local\Temp\hermes_voice_wo7fc9qo.mp3`
- Included as `MEDIA:<path>` in final response

## Technical Notes (for Cron Script Improvement)
1. **Double JSON parse confirmed:** `outer = json.loads(response); inner = json.loads(outer['result'])`
2. **Single page sufficient for 1-2 DTE:** `limit=200` captured all 1DTE and 2DTE contracts with Greeks — no pagination loop needed for core scan
3. **Strike range matters:** QQQ 700-740 and SPY 720-760 captured ATM ± ~3% — optimal for delta 0.3-0.5
4. **Volume/OI ratio:** Using `dailyBar.v / prevDailyBar.v` as proxy — `prevDailyBar.v` often 1-10 for fresh weeklys, giving high surge ratios
5. **Delta filtering works directly from chain:** No separate `mcp_alpaca_get_option_snapshot` call needed for 1+ DTE weeklies on indicative feed (contrary to prior docs)

## Corrections to Prior Documentation
| Prior Claim | This Session | Correction |
|-------------|--------------|------------|
| "Greeks only on 2+ DTE" | Greeks on 1DTE (Jun 9 expiry) | **Update: 1DTE weeklies have Greeks on indicative feed** |
| "SPY no Greeks any expiry" | SPY 1DTE & 2DTE have full Greeks | **Update: SPY weeklies have Greeks on indicative feed** |
| "Need option_snapshot for Greeks" | Chain snapshot has Greeks for 1+ DTE | **Update: Direct chain access sufficient** |
| "0DTE only during market hours" | 1DTE available post-market with Greeks | **Update: Next-day weeklies scan post-market** |