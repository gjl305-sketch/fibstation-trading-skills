# Crypto Stop Monitor — Actual Implementation (Session 2026-06-09, updated)

## Current Script: `/c/Users/germi/AppData/Local/hermes/scripts/crypto-stop-monitor.py`

### Implemented Signals (Auto-Executing)

| Signal | Threshold | Action |
|--------|-----------|--------|
| **Hard Stop** | P&L < -8% | **Places stop_limit sell order** (if no sell exists for symbol) |
| **Warning** | P&L < -5% | Alert only |
| **ATR Volatility** | |current - entry| / entry > 12% | Alert only |
| **Gave Back Profits** | -1% < P&L < +1% (was previously > +5%) | Alert only |

### Design vs. Reality Gap (Remaining)

| Designed Feature | Status | Notes |
|------------------|--------|-------|
| ATR trailing stop (3× ATR from high-water mark) | ❌ Not implemented | Script uses fixed 12% volatility threshold instead |
| MACD crossunder exit (1h) | ❌ Not implemented | No MACD computation in script |
| Time stop (48h no candle above entry) | ❌ Not implemented | No position duration tracking |

### Auto-Execute Logic (Added 2026-06-09)

When P&L drops below -8%:
1. Check for existing sell orders (`get_open_sells(sym)`)
2. If no sell exists → place `stop_limit` order with:
   - `stop_price` = entry × 0.92 (8% below entry)
   - `limit_price` = stop_price × 0.995 (0.5% below stop for slippage)
   - `time_in_force` = "gtc"
   - `position_intent` = "sell_to_close"
3. If sell already exists → log warning, skip
4. If order fails → log error with details

### Cron Delivery

The script's stdout is auto-delivered to Telegram via cron platform config. No manual Telegram API calls needed. Returns `[SILENT]` when no alerts triggered.

### Credential Loading

Env-var-first pattern:
```python
key = os.getenv("ALPACA_API_KEY")
secret = os.getenv("ALPACA_SECRET_KEY")
# Falls back to config.yaml if not in env
```

### Verification Run (2026-06-10 12:59 UTC)

```
🪙 CRYPTO STOP MONITOR — 12:59 UTC
   3 positions checked

🟡 GAVE BACK: DOGEUSD 37676.53 entry=$0.0842 now=$0.0839 P&L=-0.36% — profits evaporating
```

3 positions monitored, 1 "gave back profits" warning, no hard stops hit.
