# Crypto Stop Thresholds Pattern

Different stop thresholds between equity and crypto trading.

## Equity vs Crypto Thresholds

| Asset Class | Hard Stop | Warning Threshold | Time-in-Force |
|-------------|-----------|-------------------|---------------|
| Equities (momentum-scalping-strategy) | -3.5% | -5% | `gtc` (GTC) |
| Crypto (crypto-trading-bot) | -8% | -5% | `gtc` (GTC) |

## Rationale

Crypto positions use wider stops because:
- 24/7 markets have wider swings
- Lower liquidity than major equities
- No shorting available on free/paper tier (long-only)
- Weekend volatility patterns differ from weekday equities

## Stop Monitor Behavior

When P&L crosses thresholds:

| P&L Range | Action |
|-----------|--------|
| `pl_pct < -8` | AUTO-SELL: place stop_limit order. Stop: entry * 0.92, Limit: stop * 0.995 |
| `pl_pct < -5` | **WARNING**: alert only, NO action |
| `pl_pct < -5 AND no stop orders active` | **SYSTEM FAILURE**: urgent voice alert, immediate exit recommended |
| `-1 < pl_pct < 1 and current > entry * 0.95` | PROFIT GIVEBACK: was up, now flat |

## Voice Alert Thresholds

Per `crypto-stop-monitor-delivery.md` and `momentum-scalping-strategy`:

| Trigger | Voice Required? |
|---------|-----------------|
| AUTO-SELL (stop triggered) | Yes - urgent |
| WARNING (-5% approaching) | Yes (2026-06-22 pattern) |
| VOLATILITY spike | Yes |
| PROFIT GIVEBACK | Yes |
| All healthy | No - silent |

## Session Example: DOTUSD 2026-06-22

- Entry: $1.0153 → Current: $0.9591
- P&L: -5.54% (between warning and hard stop)
- No stop orders active for protection
- Voice alert sent: "DOTUSD at five point five four percent loss, approaching negative eight percent hard stop"