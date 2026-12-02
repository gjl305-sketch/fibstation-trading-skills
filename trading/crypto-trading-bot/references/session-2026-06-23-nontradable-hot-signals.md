# Session 2026-06-23 — All Hot Signals Non-Tradable on Alpaca

## Scenario
CoinGecko scan detected 10 hot signals meeting the criteria (≥3% 1h momentum, ≥0.05 vol/mcap ratio). However, **zero were available for trading on Alpaca paper account**.

## Hot Signals Found

| Symbol | 1h Change | vol/mcap | Volume | Alpaca Status |
|--------|-----------|----------|--------|---------------|
| SYN | +19.6% | 1.71x | $113.4M | ❌ Not tradable |
| HEI | +19.6% | 1.97x | $21.8M | ❌ Not tradable |
| BEL | -3.8% | 2.65x | $34.1M | ❌ Not tradable |
| TT | +4.9% | 2.33x | $23.4M | ❌ Not tradable |
| H | -6.2% | 0.20x | $37.7M | ❌ Not tradable |
| O | -3.1% | 0.22x | $20.1M | ❌ Not tradable |
| TST | -4.9% | 1.84x | $19.6M | ❌ Not tradable |
| PARTI | -3.4% | 1.28x | $15.9M | ❌ Not tradable |
| OPN | -4.9% | 0.93x | $12.4M | ❌ Not tradable |
| T | -4.2% | 0.27x | $10.7M | ❌ Not tradable |

## Alpaca Crypto Availability Check

The available symbols on Alpaca (73 total) are primarily major pairs:
- BTC/USD, ETH/USD, SOL/USD, AAVE/USD, DOT/USD, XRP/USD
- AVAX/USD, LINK/USD, POL/USD (MATIC), UNI/USD, NEAR/USD
- Many smaller momentum coins are NOT supported

## Delivery Pattern Applied

Since no Alpaca-tradable hot signals were found, but positions existed in the 2-5% range without stop protection:

1. **Report**: "No Tradable Hot Signals" with informational table
2. **Voice**: Generated via `text_to_speech` alerting positions without protection
3. **Text**: Full position state with risk warning

## Key Takeaway

Always filter CoinGecko hot signals through Alpaca availability before treating as actionable. Momentum coins with high volume surges are often newer/smaller projects not yet supported by Alpaca's crypto market. Report non-tradable signals as informational only, then shift focus to position monitoring.