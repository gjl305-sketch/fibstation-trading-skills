# Trading Scripts Inventory — 2026-07-20

## Scripts That Actually Exist

### profiles/hermes-trading/scripts/
- `stock-gapper-trader.py` — THE primary trading bot. Has old parameters (STOP_ATR_MULT=1.0, MIN_GAP_PCT=5.0, MIN_REL_VOL=3.0, MIN_DOLLAR_VOL=$250K, PRICE_MIN=$0.50).

### scripts/ (root)
- `scalp_status_routine.py` — status check
- `scanner_debug.py` — scanner debugging
- `stock-monitor.py` — stock monitoring

## Scripts That DON'T Exist (but are documented/referenced)

These scripts are referenced in skills (germ-strategy, momentum-scalping-strategy, self-improving-agent) but were NOT found on disk as of 2026-07-20:

| Script | Referenced In | Status |
|--------|--------------|--------|
| `ross-scalper.py` | self-improving-agent, momentum-scalping-strategy | MISSING |
| `ross-monitor.py` | self-improving-agent | MISSING |
| `germ_exit_strategy.py` | germ-strategy | MISSING |
| `alpaca_ross_backtest.py` | germ-strategy | MISSING |
| `ml4t_validation.py` | germ-strategy | MISSING |
| `forward_test_ross.py` | germ-strategy | MISSING |

## Implications
- Skills that reference `ross-scalper.py` as "primary execution" are stale — `stock-gapper-trader.py` is the actual running bot
- germ-strategy's "Files" section lists scripts that don't exist — needs update
- Parameter drift is real: skill recommends 7% gap / 4x vol / $1M dollar vol but bot has 5% / 3x / $250K

## Verification Command
```bash
# Check if a referenced script exists
find "$HOME/AppData/Local/hermes" -name "ross-scalper.py" 2>/dev/null

# Check actual bot parameters
grep -E "^(MIN_GAP_PCT|MIN_REL_VOL|STOP_ATR_MULT)" profiles/hermes-trading/scripts/stock-gapper-trader.py
```
