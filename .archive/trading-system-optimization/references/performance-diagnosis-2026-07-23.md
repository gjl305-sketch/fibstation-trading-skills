# Performance Diagnosis: -39% Alpaca, -$54K Moomoo (2026-07-23)

## Alpaca Paper Account
| Metric | Value |
|--------|-------|
| Start (30d ago) | $127,386 |
| Current | $77,729 |
| P&L | -$49,657 (-39.0%) |
| Max Drawdown | -39.0% (entire period downhill) |
| Equity positions at close | 0 (all flattened) |
| Buying power restored | $77,824 |

## Moomoo SIMULATE Account
| Metric | Value |
|--------|-------|
| Total Assets | $864,348 |
| Cash | -$53,662 (margin debt) |
| Market Value | $918,011 |
| Unrealized P&L | -$53,983 |
| Positions | 21 (most underwater) |

### Worst Moomoo Losers
| Symbol | Cost Basis | P&L | % |
|--------|-----------|-----|---|
| ZCMD | $74,400 | -$37,600 | -50% |
| LBGJ | $18,889 | -$18,555 | -98% |
| TGHL | $30,950 | -$15,803 | -51% |
| JTAI | $19,794 | -$6,965 | -35% |
| LABT | $79,065 | -$6,777 | -9% |

### Only Winners
| Symbol | P&L | % |
|--------|-----|---|
| WLDS | +$33,715 | +8053% |
| PAVS | +$7,671 | +1530% |
| INLF | +$4,012 | — |

## Root Causes (6 Issues)

### 1. No Stop-Losses Placed
Old code used `place_market_sell()` for stops. Market orders rejected in extended hours. Stops never activated. Positions rode -50% to -98% with no exit.

**Fix:** `place_exit_order()` — limit sell at -10% (extended hours) or native `trailing_stop` (regular hours).

### 2. No EOD Flatten
Positions held overnight. Gap downs destroyed them (LBGJ -98%, TGHL -51%).

**Fix:** EOD flatten at 3:50 PM ET enforced in code. Limit sell at 99% of current price.

### 3. Shorts on Alpaca
CRNX -$83K short consumed all buying power ($0 BP) for weeks. Momentum scalping is LONG-ONLY.

**Fix:** All shorts closed. Code enforces long-only. If shorts appear, flatten immediately.

### 4. Over-Leveraged Moomoo
$918K market value on $864K assets. Cash negative -$53K. Bot bought everything in top 10 without sizing discipline.

**Fix:** Position sizing: 10% equity per core position, 3% for scalp zone. Max 10 positions.

### 5. Trade Logging Absent
Only 1 trade in `trade_outcomes.json`. Can't learn from mistakes if not recorded.

**Fix:** RAG pipeline built (809 docs). Event daemon logs every fill/cancel/reject to `trading_events.jsonl`.

### 6. Bot State Not Persisted
Moomoo scalper state file didn't exist. Bot re-buying positions it already held.

**Fix:** State persistence in `moomoo_scalper_state.json`. Daily stats reset on new day.

## Fixes Applied (All in Code)

| Fix | File | Lines |
|-----|------|-------|
| Market orders removed | ruthless-momentum-scalper.py | All exit functions |
| Limit sell at stop price (ext hours) | ruthless-momentum-scalper.py | `place_exit_order()` L370-395 |
| Native trailing_stop 3% (reg hours) | ruthless-momentum-scalper.py | `place_trailing_stop_sell()` L339-348 |
| 10% hard stop enforced | ruthless-momentum-scalper.py | `STOP_PCT = 0.10` L48 |
| EOD flatten 3:50 PM ET | ruthless-momentum-scalper.py | Phase 4 L614-624 |
| Telegram alerts | ruthless-momentum-scalper.py | `send_telegram_alert()` L148-170 |
| Moomoo scalper (same rules) | moomoo-ruthless-scalper.py | Full script |
| Event daemon (WS + push) | trading-event-daemon.py | Full script |
| RAG pipeline | trading-rag-ingest.py | Full script |
| yfinance WebSocket feed | live-data-feed.py | Full script |
| Cron 3-min interval | cron job ef644d97a5eb | Schedule field |

## 10% Loss Goal
Enforced in code:
```python
STOP_PCT = 0.10        # 10% hard stop
TRAIL_STOP_PCT = 3.0   # 3% trailing from high (regular hours)
```
- Extended hours: limit sell at entry × 0.90
- Regular hours: `trailing_stop` at 3% trail — exits earlier if momentum dies
- EOD flatten: no overnight holds — eliminates gap-down risk
