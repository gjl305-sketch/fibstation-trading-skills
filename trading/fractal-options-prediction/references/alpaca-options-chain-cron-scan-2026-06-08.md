# Alpaca Options Chain Cron Scan — 2026-06-08 20:22 ET (Sunday Pre-Market)

## Session Summary
Ran the 15-min scheduled options scanner via Hermes cron. Scanned QQQ and SPY option chains (0-14 DTE) using Alpaca MCP tools.

## Underlying Context
| Symbol | Price | Prev Close | Change | IV Context |
|--------|-------|------------|--------|------------|
| QQQ | 715.53 | 705.38 | **+1.44%** | IV ~27-29% on weeklies |
| SPY | 739.24 | 737.45 | +0.24% | **IV 16-18% (cycle lows)** |

## Chain Data Retrieved
- **QQQ**: 400 contracts (2 pages, expiries 260609-260610)
- **SPY**: 400 contracts (2 pages, expiries 260609-260611)
- **Feed**: Indicative (free tier)
- **Key Finding**: 1+ DTE weeklies **include Greeks and IV directly** in chain snapshot. 0DTE also has Greeks/IV on indicative feed (updated from prior docs).

## Filter Criteria Applied
- DTE: 0-14 days
- Volume/PrevVol ratio > 0.5 (surge)
- Volume ≥ 100
- |Delta| 0.3-0.5 (where available)
- Distance from ATM ≤ 5%

## Qualified Contracts
| Symbol | Contracts |
|--------|-----------|
| QQQ | **41** |
| SPY | **26** |

## Top 3 Setups Generated

### 1. QQQ 719C 0DTE (Mon Jun 9 Exp) — LONG CALL 🟢
- **Symbol**: `QQQ260609C00719000`
- **Delta**: 0.37 | **Gamma**: 0.037 | **Theta**: -1.92 | **IV**: 26.9%
- **Premium**: $2.47 / $2.55 (mid **$2.51**)
- **Volume**: 29,675 (19.7× prev day)
- **Catalyst**: QQQ +1.5% from Fri close, heavy OTM call buying at 718-719 strikes
- **Entry**: $2.50-2.55 | **Stop**: 50% decay ($1.25) | **Target**: 25-50% gain | **Max Hold**: EOD Mon

### 2. SPY 739P 0DTE (Mon Jun 9 Exp) — LONG PUT 🔴
- **Symbol**: `SPY260609P00739000`
- **Delta**: -0.48 | **Gamma**: 0.061 | **Theta**: -1.26 | **IV**: **16.8%** (cycle low)
- **Premium**: $2.45 / $2.46 (mid **$2.46**)
- **Volume**: 57,374 (13.4× prev day)
- **Catalyst**: SPY IV at cycle lows = cheap puts; massive ATM put volume = hedging/downside bets
- **Entry**: $2.45-2.50 | **Stop**: 50% decay ($1.23) | **Target**: 25-50% gain | **Max Hold**: EOD Mon

### 3. QQQ 719C 1DTE (Tue Jun 10 Exp) — LONG CALL 🟢
- **Symbol**: `QQQ260610C00719000`
- **Delta**: 0.41 | **Gamma**: 0.026 | **Theta**: -1.48 | **IV**: 27.9%
- **Premium**: $4.34 / $4.41 (mid **$4.38**)
- **Volume**: 8,602 (12.7× prev day)
- **Catalyst**: Same 719 strike as 0DTE with extra theta buffer
- **Entry**: $4.35-4.45 | **Stop**: 50% decay ($2.20) | **Target**: 25-50% gain | **Max Hold**: Exit Mon EOD

## Technical Notes
- **Double-encoded JSON**: `mcp_alpaca_get_option_chain` returns `{"result": "{\"snapshots\":{...}}"}` — must parse `result` field as JSON
- **Pagination**: Use `next_page_token` from first response in subsequent `page_token` param
- **Greeks availability**: Verified on indicative feed for 0DTE and 1+ DTE weeklies (contrary to earlier belief that 0DTE lacks Greeks)
- **Volume surge calc**: `dailyBar.v / prevDailyBar.v` — prevDailyBar is prior *trading day* (Fri for Mon scan)
- **Strike parsing**: Symbol format `QQQ260609C00719000` = QQQ + 260609 (YYMMDD) + C + 719.000 (strike×1000)

## Voice Delivery
Generated TTS alert via `cron-voice-deliver.py` — delivered to Telegram with audio attachment.

## Next Steps
- Monitor Monday open for fill on 0DTE setups
- Re-scan at 9:30 AM ET for intraday momentum shifts
- Track SPY IV expansion from cycle lows as potential volatility trade