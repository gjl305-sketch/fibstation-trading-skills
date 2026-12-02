# Saturday Crypto Mode — 2026-06-27

## Trigger
User said "it's Saturday and you should be focusing on crypto trades right now" — correction that equity scanners (Mon-Fri) should not be the focus on weekends. Crypto is 24/7 with weekend priority.

## Situation
- All equity cron jobs use `1-5` day-of-week schedules — they fire on weekdays only and are correctly idle on Sat/Sun.
- No crypto cron jobs were running on Saturday 2026-06-27 — all had been removed Jun 24.
- 7 crypto positions were open on Alpaca paper with **zero stop orders**.
- DOT/USD at -8.2% exceeded -8% hard stop → sold at $0.8157.
- DOGE/USD at -5.7% (past -5% warning) remained open with no stop protection.
- XRP/USD at -4.1% in -2% to -5% danger zone with no stop orders.
- The `crypto-momentum-scanner.py` and `crypto-trading-bot-scanner.py` both returned `[SILENT]` — weekend volume too low for Stage 1 filter.
- `crypto-scanner-diagnostic.py` confirmed Stage 1 (Volume > $5M + spike 1.5x avg) blocked all 50 scanned coins.
- `cron_crypto_scan.py` (CoinGecko broad scanner, lower thresholds) found 2 signals: SLX score 90, H score 20. Neither was tradable on Alpaca.

## Actions Taken
1. **Sold DOT/USD** (hard stop violation at -8.2%) → market sell filled at $0.8157, loss ~$375
2. **Restarted dashboard** on port 8767
3. **Created weekend-specific cron jobs:**
   - `crypto-weekend-scanner` — `*/15 * * * 0,6`, no_agent, script: `crypto-momentum-scanner.py`
   - `crypto-weekend-stop-monitor` — `*/5 * * * 0,6`, no_agent, script: `crypto-stop-monitor.py`
4. Flagged DOGE (-5.7%), XRP (-4.1%), LINK (-2.9%) as unprotected

## Patterns
- **Weekend volume dip**: Alpaca-based crypto scanners (volume + momentum stage filters) return `[SILENT]` on weekends. Fall back to CoinGecko broad scanner (`cron_crypto_scan.py`) which uses lower volume thresholds and finds signals even in quiet markets.
- **Weekend stop monitor**: Critical — crypto moves 24/7, stop protection doesn't take weekends off. DOT hit -8.2% on Saturday.
- **Cron schedule**: Use `0,6` for day-of-week to scope weekend-only jobs. Weekday jobs use `1-5`.
- **Moomoo limitation**: Moomoo OpenD (this instance) does not support crypto pairs. All crypto trading goes through Alpaca.