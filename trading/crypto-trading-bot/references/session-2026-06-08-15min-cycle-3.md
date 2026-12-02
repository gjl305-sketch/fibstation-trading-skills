# 15-Min Cycle Execution Log — 2026-06-08 08:15 UTC

## Cycle Summary
Manual execution of the `crypto-trading-bot-15min` / `autonomous-crypto-tradebot-agent` workflow (the agent-based cron had auth store lock timeout; manual terminal execution succeeded).

## Steps Executed

1. **CoinGecko Scanner** (`fast-crypto-scanner.py --min-change 3`)
   - 51 gainers, 31 losers (>3% threshold)
   - Many top gainers (BEAT, ALLO, PIPPIN, SIREN, STG) not tradeable on Alpaca
   - Major pairs rarely appear as "movers" on CoinGecko

2. **Position Check** (Alpaca REST `/v2/positions`)
   - 11 positions total (6 crypto, 5 equity)
   - Crypto: AAVE, ADA, AVAX, DOGE, ETH, LINK, PEPE
   - ETH: 50% scale-out filled @ $1,642.83; 30% @ $1,721.06 open
   - LINK: 50% scale-out filled @ $7.875; 30% @ $8.25 open

3. **MACD Validation** (Alpaca REST bars with `start=` 5 days ago → 50 bars)
   - 11 major pairs queried individually (avoids pagination limit of 7 bars)
   - All MACD(12,26,9) computed on 1h candles
   - **Result**: No new entries — no pair had BULLISH MACD + histogram UP + vol_ratio > 1.5x
   - Volume ratios extremely low (0.00x–0.59x most pairs); only DOT (2.39x) and AAVE (1.88x) elevated

4. **Scale-Out Orders Placed** (5 new limit sells, GTC)
   - DOGE 50% @ $0.0882 (+5% from $0.084 entry)
   - ADA 50% @ $0.1700 (+5% from $0.162 entry)
   - AAVE 50% @ $65.73 (+5%) + 30% @ $68.86 (+10%)
   - PEPE 50% @ $0.00000291 (+5% from $0.00000277 entry)
   - Sequence: 50% first, then 30% (correct per skill)

5. **Stop Monitor Health** (`crypto-stop-monitor-1min`)
   - Last run: 2026-06-08T03:20:14 UTC — status: ok
   - Delivery failing (Telegram connect error) but execution succeeds

6. **Voice Delivery** (`cron-voice-deliver.py`)
   - Generated MP3 delivered via MEDIA tag

## Key Confirmations

- **Bars pagination fix works**: `start=` parameter guarantees 50 bars for MACD(12,26,9)
- **Scale-out pattern validated**: 50% → 30% sequence avoids "insufficient qty" 403
- **Volume filter working as designed**: Low vol_ratio correctly suppresses entries during quiet hours
- **Agent cron has auth lock issue**: `autonomous-crypto-tradebot-agent` times out on auth store lock; manual execution via terminal tools works
- **Credential loading**: REST API calls via terminal (bash) work with config.yaml extraction; Python scripts need `os.path.expanduser()` for config path

## Open Orders After Cycle
- ETH 30% @ $1,721.06 (GTC)
- LINK 30% @ $8.25 (GTC)
- DOGE 50% @ $0.0882 (GTC)
- ADA 50% @ $0.1700 (GTC)
- AAVE 50% @ $65.73 (GTC)
- AAVE 30% @ $68.86 (GTC)
- PEPE 50% @ $0.00000291 (GTC)