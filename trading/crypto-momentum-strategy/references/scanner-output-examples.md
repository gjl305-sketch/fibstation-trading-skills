# Scanner Output Examples

Real output examples from `crypto-momentum-scanner.py` to help distinguish normal vs error states.

## Normal Output - No Hot Signals (Flat/Bearish Market)

```
🪙 CRYPTO MOMENTUM SCANNER
⏰ 03:03 PM ET — Monday

📊 PRICE MOVEMENT > Everything Else
Strategy: Momentum + Volume Confirmation
Target: 8-15% | Stop: -3.5% | Scale: 50% at +8-10%

🔴 TOP LOSERS (potential bounce plays)

  1. NEAR       -3.3%         $2.11  Vol:$260.1M

⚠️ Risk: -3.5% stop | Scale 50% at +8-10%
⚠️ DYOR — Not financial advice
```

This is **NOT an error** - it means no Alpaca-tradeable coins met the momentum + volume threshold (2.5%+ 1h + volume confirmation). The scanner correctly filters to tradeable pairs only.

## Normal Output - Hot Signals Present

```
🪙 CRYPTO MOMENTUM SCANNER
⏰ 11:20 AM ET — Thursday

🔥 HOT SIGNALS (50+ score - tradeable momentum plays)

  1. SOL   🔥  +8.4% 1h    $75.23  Vol:$3.1B  Score: 72

📈 NOTABLE GAINERS (30-49 score)
  2. AVAX      +5.2% 1h    $6.45  Vol:$180M  Score: 45
  3. LINK      +3.8% 1h    $8.92  Vol:$150M  Score: 38
```

When "🔥 HOT SIGNALS" appears, generate voice alert via `sendVoice` endpoint.

## Error Output - API Connectivity Issues

- Script exits with code != 0
- Empty stdout
- "CoinGecko API timeout" in stderr

Retry after 30 seconds or check network.

## Quick Triage

| Pattern | Meaning | Action |
|---------|---------|--------|
| `Hot signals: 0` or `No hot signals` | Normal - flat/red market | Text only to Telegram |
| `Hot signals: N` (N > 0) | Momentum opportunities | Generate voice + sendVoice |
| Empty stdout / exit code != 0 | API/network issue | Retry or debug |
| `total_scanned: 0` in JSON | Scanner error | Check connectivity |