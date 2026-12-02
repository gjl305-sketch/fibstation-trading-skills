# Ross Scalper Cron Swap — Session 2026-06-25

## Overview
Replaced `stock-gapper-trader.py` with `ross-scalper.py` as the primary execution bot. The old stock-gapper-trader.py had parameter drift (loose aggressive-mode settings) while ross-scalper.py was written from scratch with correct Ross Cameron parameters.

## Changes Made

### 1. Cron Job Updates
| Cron Job | Old Script | New Script | Status |
|----------|------------|------------|--------|
| trading-bot-scanner | stock-gapper-trader.py | ross-scalper.py | ✅ Updated |
| trading-bot-monitor | stock-monitor.py | ross-monitor.py | ✅ Updated |
| trading-bot-eod-cleanup | stock-eod.py | ross-eod.py | ✅ Updated |

### 2. ross-scalper.py — Primary Execution Bot
**Strategy**: Ross Cameron-style aggressive momentum scalper
- Scans: top 10 daily gainers, 30%+ gap, 5x+ volume
- Entry: 10% portfolio per trade
- Hard stop: 6% fixed from entry
- Trailing: 3% once in profit (from high)
- Stall detection: RSI divergence, MACD cross, volume shrink, 3+ red candles
- Re-entry: 60s cooldown after exit, fresh volume spike + green candle
- Max hold: 5 minutes per leg
- No trade > 5 minutes

### 3. Wrapper Scripts (unchanged pattern)
- `ross-monitor.py` → runs `ross-scalper.py --monitor`
- `ross-eod.py` → runs `ross-scalper.py --eod`

### 4. Parameter Verification (All Match User Spec)
| Parameter | Value | Spec |
|-----------|-------|------|
| MAX_PORTFOLIO_PCT | 0.10 | 10% per entry |
| HARD_STOP_PCT | 0.06 | 6% hard stop |
| TRAIL_STOP_PCT | 0.03 |  | 3% trailing |
| MIN_GAP_PCT | 30.0 | 30%+ gap |
| MIN_REL_VOL | 5.0 | 5x+ volume |
| MIN_DOLLAR_VOL | 500_000 | $500K min |
| MAX_SPREAD_PCT | 2.0 | 2% max spread |
| PRICE_MIN | 0.50 | $0.50 min |
| PRICE_MAX | 200.0 | $200 max |
| MAX_POSITIONS | 10 | 10 concurrent |
| MAX_LEG_MINUTES | 5 | 5 min max hold |
| RE_ENTRY_COOLDOWN_SEC | 60 | 60s cooldown |

### 5. TDD Test Coverage Created
**File**: `scripts/test_ross_scalper.py` (21 tests)

| Category | Tests |
|----------|-------|
| Config validation | 1 |
| Position sizing | 3 |
| Strength ranking | 3 |
| Momentum stall detection | 5 |
| Entry/re-entry logic | 4 |
| Stop calculations | 2 |
| Trading limits | 2 |
| Re-entry cooldown | 2 |

**Critical test data patterns**:
- Momentum stall requires 30+ bars minimum
- Volume shrink test needs proper volume distribution (first 3 bars = entry volume)

### 6. Verification
- `python3 test_ross_scalper.py` → 21/21 pass
- `python3 test_dashboard.py --port 8767` → 11/11 pass
- `python3 ross_scalper.py` → silent (no 30%+ gappers at 4 AM CT)

### 7. Files
| File | Purpose |
|------|---------|
| `ross-scalper.py` | Primary bot (24KB) |
| `ross-monitor.py` | Monitor wrapper (233 bytes) |
| `ross-eod.py` | EOD wrapper (221 bytes) |
| `test_ross_scalper.py` | 21 TDD tests |
| `REVIEW_SUMMARY.md` | Session review |

### 8. Old stock-gapper-trader.py Status
**Archived but NOT deleted** — preserved for reference. Still has aggressive-mode parameters (MIN_GAP_PCT=1.5, etc.). No cron jobs reference it.

### 9. Key Learning
**Parameter drift confirmed**: The old bot's documented "improvements" in self-improving-agent skill never actually landed in the code. ross-scalper.py written from scratch avoids this entirely.

**Always verify**: `grep -E "^(MIN_|MAX_|STOP_|PRICE_|GAP_|HARD_STOP)" ross-scalper.py`