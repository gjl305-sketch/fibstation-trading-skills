# Faithful backtest vs real account history — 2026-08-03

Session detail: the "correct strategy" backtest (10% hard+trail, no target, no scale-out)
was pushed from a naive per-symbol loop → +costs → +max-5-concurrency portfolio sim → and
finally compared directly against the live paper accounts. The lesson: a backtest that
ignores live execution is fantasy; always mirror the live rules AND check real history.

## Backtest (theoretical, 44-mover universe, 6-mo daily, costs slip 0.25%/side + fees)
Faithful portfolio sim (MAX-5 concurrent, 10%-of-current-equity, whole shares), walk-forward:
- IN-SAMPLE (first 60%): 108 trades, 63.9% win, +$257K, PF 5.7x
- OUT-OF-SAMPLE (last 40%): 86 trades, 59.3% win, +$940K, PF 19.7x, end equity $1,039,845

Caveats that inflate even this "faithful" run: curated universe (I pre-picked the 44 movers),
optimistic gap fills (enter at open, trail hits low exactly), and the OOS window captured the
strongest momentum regime (HYFM, FCUV, RITR ran huge). Realistic live edge is far thinner —
the earlier conservative July OOS walk-forward was ~PF 1.06x.

## Real paper accounts, live (2026-08-03, pulled from broker REST/SDK)
| Desk | Acct / key | Start | Now | Change |
|------|-----------|-------|-----|--------|
| ACCT1 (10K) | PA3WZMEZXK3E / PK6S4 | $10,000 | $9,337.08 | -$663 (-6.6%), no positions |
| ACCT2 (80K) | PA3GVV0V403D / PK36A | $80,672 | $57,071.24 | **-$23,600 (-29.3%) TODAY** |
| Moomoo SIM ($1M) | FUTUSECURITIES | ~$893K peak | $583,717.60 | -35% from peak |

ACCT2 was grinding flat all month (~$83K→$81K) then collapsed -29% in one session — because
the stop-loss path was broken (EZRA/YYAI bled to -28%/-44%; positions held unflagged). Only a
BAND fractional dust (0.02 sh, <$1) remained after flatten — a no-fractional violation to sweep.

## Account-key map (so a future session stops fumbling)
- ACCT1 (PK6S4): `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` in
  `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\.env`
- ACCT2 (PK36A, "hermes-crypto"): `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY`
  in `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\.env` (NOT the hermes-trading .env —
  that one's "live-data" value is an `AK...` market-data key that 401s on paper-api).
  The acct2 scalper `_load_account2_creds()` reads these from the overhaul .env.
- Both paper API base = `https://paper-api.alpaca.markets`.

## Runnable reference
`germ_strategy_backtest.py` (overhaul repo) — the faithful portfolio-sim version with cost
model + walk-forward + real-account side-by-side framing. Saved JSON: `germ_backtest_portfolio_result.json`.
