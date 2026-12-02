# Canonical Risk Parameters (2026-08-03)

## Strategy revision (2026-08-03)
User directive: "want 10%" — 10% fixed trailing stop, NO profit target, NO ratchets, NO scale-outs.

Source of truth: `trading/germ-strategy` SKILL.md.

## Parameters
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% fixed (never changes)** | Ride winners until stop-out |
| Hard stop | **10%** | Same as trail — only protection in premarket |
| Scale-out | **NONE** | Full position, no partial exits |
| Profit target | **NONE** | Trail does all the work — no cap on winners |
| Stop movement | NEVER ratcheted | Trailing stop is fixed at 10% |
| Position sizing | 10% of equity (POSITION_PCT_MAX) | No override |
| Max positions | 5 (top 5 only) | |
| Session | 4:00 AM – 4:00 PM ET | No after-hours trading |
| EOD flatten | 3:50 PM ET regular + 7:55 PM extended | |

## Retired parameters (DO NOT USE)
- 8% trailing stop — retired, replaced by 10%
- 30% hard profit target — retired
- Ratchet ladder (+8%/+15%/+23%) — retired
- ATR-based stops (3.0x/3.5x) — retired
- 30% position size override — retired (was `equity * 0.30` in Alpaca script)
- Dynamic stop widening (12-18% on big winners) — retired

## Execution locations (canonical)
- Root `scripts/` — what crons actually run (workdir field)
- `profiles/hermes-trading/scripts/` — profile mirror (may drift)
- `Desktop/trading-system-overhaul-2026-07-23/scripts/` — refactor copy (not live)

Always patch root `scripts/` first, then diff against the other two copies.
