# Crypto Quote Source Notes

## What worked
- CoinGecko scanner ran via `fast-crypto-scanner.py`.
- Alpaca crypto 1h bars for major pairs (AVAX, ETH, BTC) returned 50 bars when requested with `start=`.
- Account and positions/orders REST endpoints authenticated successfully with `paper-api.alpaca.markets`.

## What failed
- Crypto latest-quote request returned `401 Authorization Required` without confirming required headers/token scope, so no usable bid/ask was available for spread/entry validation this run.

## Operational notes
- When quote retrieval fails, treat the symbol as quote-unverifiable for this cycle and skip quote-dependent entries.
- Keep bars-only systems running; add explicit "quote success/fail" status in cron output so silent-mode rules don’t swallow this.
