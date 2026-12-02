---
name: germ-strategy
description: Germ's actual gap-up momentum strategy. Pure price/volume breakout on top-5 gainers with 10% trailing stop ride-to-exit. No profit target, no ratchets, no scale-outs.
category: trading
tags: [momentum, gap-up, catalyst, trailing-stop, exit]
---

# Germ's Trading Strategy

## THE RULE: NEVER BUY ON THE WAY DOWN
Only buy gap UPS. Only green candles. Never chase red.

## Entry
- **Top gainers only** — materially strong movers: **25% day change hard minimum**, ~30%+ preferred (owner directive 2026-09-13). This is a UNIVERSE QUALIFICATION threshold, distinct from the 3% used for sizing/daily-loss.
- **Only current top 5** — enter when stock enters top 5, exit when it falls out
- **Green candle only** — buy the bounce, not the dump
- **Volume 5x+** relative volume average
- **Verify pre-market RVOL** — 5-10x+ before entry

## Exit
- **Trailing stop only** — 10% fixed (never ratcheted, never adjusted)
- No fixed profit target — ride winners until trailing stop stops them out
- No scale-out ratchets — full position held until exit; the deterministic REDUCE below is a thesis-trim, not a ratchet
- Strategy EXIT before the protective stop on thesis deterioration (rank out of top-5, -10% floor, volume death, bearish MACD, gravestone doji, exhaustion)
- REDUCE (partial, half) on a meaningful red candle with fading (but not dead) volume; the protective stop backstops the remainder
- Hard stop at -10% from entry if trailing stop not yet active
- Trailing stop activates once position is +10% in profit

## Retired Exit Logic
- ATR ratchet ladder (+5%→+2%, +10%→+5%, etc.) — retired 2026-08-03
- ATR-based stops (3.0×/3.5×) — retired 2026-08-03
- MACD/RSI/1-min confirmation exit — retired 2026-08-03 (trailing stop replaces)
- 30% hard profit target — retired 2026-08-03

## Catalyst Types (ranked by move size)
1. Reverse Mergers — VEEE (+145%), SDOT (+247%), NXTC (+150%)
2. M&A / Acquisition — CRNX (+99% held), UPC (+245%)
3. Large Financing / PIPE — AGEN (+146%), DCOY (+227%)
4. Clinical Data — QTTB (+60%)
5. Government Contracts — ATLN (+145-202%)
6. Board/Management — JEM (+267%)

## Universe (June-July 2026 winners)
CRNX, VEEE, AGEN, QTTB, ATLN, BOLD, SDOT, UPC, DCOY, JEM, NXTC, MIMI, BIYA, LGCL, JBDI, YOOV, NEXR, AZI, FCUV, KUST

## CANONICAL RISK PARAMETERS (source of truth — 2026-07-25, revised)

> **Strategy revision (2026-08-03):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop (hard stop + trailing both at 10%), NO fixed profit target,
> NO ratchets, NO scale-outs. Ride winners until trailing stop stops them out.

Any script, cron job, or skill that states a different value is WRONG and must be
patched to match this table. Do not add a competing parameter set.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView screener) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% (fixed, never changes)** | Backtest-verified optimal |
| Hard profit target | **NONE** | Ride winners until trailing stop exits |
| Scale-out | **NONE** | Full position, no partial exits |
| Stop movement | NEVER ratcheted | Trailing stop is fixed at 10% |

### Order Rules
| Rule | Detail |
|---|---|
| Whole shares only | NEVER fractional. All qty is `int()` (2026-08-03 hard rule) |
| Entries (RTH) | Limit near mid-price; market OK for entries during RTH |
| Entries (pre-market) | Limit buy, `extended_hours=True`, TIF day |
| Hard-stop exit (RTH) | **Market** sell (guarantees fill even on a gap) |
| Hard-stop exit (pre-market / after-hours) | **Stop-limit** at/near CURRENT market price, `extended_hours=True`, TIF day — NOT a plain limit at the stop price (thin pre-market fill; market orders unavailable in extended hours) |
| Trailing stop | Only during regular hours (unsupported in extended hours on Alpaca). In extended hours the protective stop is a stop-limit at the 10% level |
| Protective stop on entry | Armed ONLY after the fill is CONFIRMED (broker position present / /v2/positions qty>0), never before (an offsetting sell on an unfilled buy could open a short). THEN VERIFIED against broker open orders (`protective_stop_verified`) |
| Alerts / exits | Listening sockets + broker-side price alerts |

### Operational Constants
| Parameter | Value | Enforced by |
|---|---|---|
| Max position size | 10% of equity | sizing |
| Max concurrent positions | 5 (top 5 only) | entry gate |
| Session window | 4:00 AM – 4:00 PM ET; no after-hours entries | scheduler |
| EOD flatten | 3:50 PM ET | cron |
| Overnight holds | NONE | EOD flatten |
| Decision logging | every scan + trade → decision_log.jsonl | all scripts |

### Retired (do NOT reuse)
- ATR-based stops (3.0×/3.5×) — retired
- Ratchet used to move stop — retired
- 30% gap figure — retained only as the PREFERRED mover strength; the hard qualification minimum is now 25%
- 30% fixed profit target — retired 2026-08-03 (ride trailing stop only)
- 8% trailing stop — retired; replaced by 10% fixed trailing stop

## Files
- scripts/germ_exit_strategy.py — strategy engine
- scripts/alpaca_ross_backtest.py — Alpaca bar data fetcher
- scripts/ml4t_validation.py — overfitting guards
- scripts/forward_test_ross.py — live signal tracker
- references/universe.md — full universe + catalyst details

## Cron
- `germ-forward-test` — weekday scheduling must stay inside 4:00 AM–4:00 PM ET; verify the active shared `scripts/cron/jobs.json` instead of relying on historical scheduler IDs.
