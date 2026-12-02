# Shorting & Dump Play Limitations on Alpaca Paper

## The Problem
Some stocks are clearly going to dump (circuit breaker halt + 350% spike), but you can't profit from the downside because:
- `shortable: false` — can't short
- `borrow_status: hard_to_borrow` — even if shortable flag is true, shares aren't available
- No options chain — can't buy puts

## How to Check Before Planning a Dump Play
1. `mcp_alpaca_get_asset(symbol)` → check `shortable`, `easy_to_borrow`, `borrow_status`
2. `mcp_alpaca_get_option_chain(underlying_symbol=symbol)` → if empty, no puts available
3. If both shorting AND puts are unavailable → **SKIP the stock entirely**

## Example: MASK (2026-06-05)
- **Setup**: 350% spike on May 28, circuit breaker halt, classic dump pattern
- **Problem**: `shortable: false`, `borrow_status: hard_to_borrow`, no options chain
- **Result**: Cannot profit from the dump. Had to skip.

## Workaround
Find a similar volatile stock that IS shortable or HAS options. The pattern (halt + spike) repeats across many small caps — you don't need THIS specific stock.

## Alpaca Paper Account Notes
- Paper accounts have more restrictive shorting than live
- Many small caps are `hard_to_borrow` even if the flag says `shortable: true`
- Options are only available on stocks with listed options (check `has_options` attribute)
- Penny stocks almost never have options
