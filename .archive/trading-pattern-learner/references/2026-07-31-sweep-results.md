# 2026-07-31 Parameter Sweep & Dynamic Stop Test

## Three-Way Sweep (10/15/20%)
Method: Backtested 21 failed-trade symbols, 3mo daily data via yfinance.
Strategy: Top-5 momentum scalping, 30% target, 5x vol gate, 10% position size.

| Trail % | Trades | Win% | Total P&L | PF | Stops |
|---------|--------|------|-----------|----|-------|
| **10%** | 99 | 37.4% | **+$931,595** | **16.76x** | 91 |
| 15% | 95 | 35.8% | +$846,883 | 11.41x | 87 |
| 20% | 88 | 38.6% | +$832,160 | 10.33x | 80 |

**Winner: 10%.** More trades, higher gross wins, tighter loss control.

## Dynamic Stop vs Fixed 10%
Dynamic logic: 10% default, 12% sub-$1, 15% at +100%, 18% at +200%.

| Mode | Trades | Win% | Total P&L | PF |
|------|--------|------|-----------|----|
| **Fixed 10%** | 99 | 37.4% | **+$3,058,135** | **37.65x** |
| Dynamic | 98 | 35.7% | +$2,627,189 | 30.50x |

Trail usage in dynamic mode: 10%=58x(44%), 12%=64x(48%), 15%=8x(6%), 18%=3x(2%).

**Conclusion**: Fixed 10% is optimal. The 12% sub-$1 rule fires too often (48%) and widens losses without capturing enough extra winners.

## Verified Blocklist (failing even with correct strategy)
NUWE (-13.9%), AMIX (-13.9%), FIEE (-11.5%), YAAS (-7.6%), GSUN (-5.7%), EGG (-1.6%)

## Implemented Changes
1. **10% locked** as canonical (BASE_TRAIL_PCT = BASE_STOP_PCT = 0.10)
2. **Watchlist re-entry**: stop/eject exits → add to watchlist at exit × 1.10
3. **Low-confidence 8% stop**: signal == 0.0 entries get 8% stop instead of 10%
4. **STOP_PCT bug fixed**: was overwritten with 3.0 after being set to 0.10 (double-definition)
5. **compute_ratchets()** now accepts `stop_pct` parameter for dynamic stop sizing