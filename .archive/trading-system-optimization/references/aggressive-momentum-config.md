# Aggressive Momentum Scalping Config

User requested "minimum guardrails, no trade limits" on 2026-06-19 for regular stock momentum scalping. These are the config constants in `stock-gapper-trader.py` (lines 58-77) that control entry/exit behavior.

## Current Aggressive Values

```python
MAX_POSITIONS = 25                  # no limits — aggressive mode
MAX_BUY_ORDERS_PER_DAY = 999       # unlimited trades
MAX_POS_PCT = 0.25                 # 25% max per position
STARTER_PCT = 0.12                 # 12% starter
STOP_ATR_MULT = 1.5               # ATR-based stop (smart)
HARD_STOP_PCT = 0.05              # 5% hard stop (room to breathe)
TRAILING_STOP_PCT = 0.07          # 7% trailing (give room)
MIN_GAP_PCT = 1.5                  # catch anything moving 1.5%+
MIN_REL_VOL = 1.0                  # any volume above baseline
MIN_DOLLAR_VOL = 25000            # $25K minimum (catch small movers)
MAX_SPREAD_PCT = 5.0               # wide spreads OK
MAX_SPREAD_PENNY = 10.0
PRICE_MIN = 0.25
PRICE_MAX = 300.0                  # catch big movers
TIME_STOP_MIN = 30                 # give trades 30 min
LOSS_LIMIT = 999                   # no circuit breaker
PENNY_LOSS_LIMIT = 10
MAX_POSITIONS_PER_SECTOR = 10      # no sector concentration limits
MIN_VOLUME_RANK = 0.1              # only skip bottom 10% volume
DAILY_GAINERS_TOP_N = 20           # take top 20 from daily gainer screen
GAP_FADE_STOP_PCT = 0.07           # 7% stop loss
GAP_FADE_STOP_PCT_PENNY = 0.12     # wider stop for penny stocks
GAP_FADE_MAX_POS_PCT = 0.10        # 10% per gap fade trade
GAP_FADE_MAX_POS_PCT_PENNY = 0.05  # 5% for penny gaps
```

## Conservative Values (Before Aggressive Override)

```python
MAX_POSITIONS = 10
MAX_POS_PCT = 0.15                 # 15%
STARTER_PCT = 0.08                 # 8%
HARD_STOP_PCT = 0.035              # 3.5%
TRAILING_STOP_PCT = 0.05           # 5%
MIN_GAP_PCT = 3.0                  # 3%
MIN_REL_VOL = 2.0                  # 2x
MIN_DOLLAR_VOL = 100000            # $100K
MAX_SPREAD_PCT = 3.0               # 3%
PRICE_MAX = 100.0
TIME_STOP_MIN = 10                 # 10 min
LOSS_LIMIT = 5                     # circuit breaker at 5 losses
PENNY_LOSS_LIMIT = 2
MAX_POSITIONS_PER_SECTOR = 4
MIN_VOLUME_RANK = 0.3
DAILY_GAINERS_TOP_N = 10
GAP_FADE_STOP_PCT = 0.05
GAP_FADE_STOP_PCT_PENNY = 0.10
GAP_FADE_MAX_POS_PCT = 0.05
GAP_FADE_MAX_POS_PCT_PENNY = 0.03
```

## How to Switch Between Modes

Edit `C:\Users\germi\AppData\Local\hermes\scripts\stock-gapper-trader.py` lines 58-77.
Replace the current values with the desired set (aggressive or conservative).
No restart needed — the next cron run picks up the new values.

## Trade-offs

| Factor | Aggressive | Conservative |
|--------|-----------|-------------|
| More entries | ✅ Lower thresholds catch more | ❌ Only high-quality setups |
| Bigger losses | ❌ Wider stops, larger positions | ✅ Tight stops, smaller sizing |
| More concurrent risk | ❌ 25 positions, 25% each | ✅ 10 positions, 15% each |
| Circuit breaker | ❌ Disabled (999 losses) | ✅ 5-loss cooldown |
| Time stop | ✅ 30 min (more patience) | ❌ 10 min (quick exit) |
