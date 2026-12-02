# Scanner Script Variants

## Primary Scanner
- `crypto-momentum-scanner.py` — Main scanner with full formatting, tradeable filter, Telegram-ready output
- Scoring: 50 pts (price) + 30 pts (volume) + 15 pts (1h momentum)
- Hot signals threshold: score >= 50

## Standalone Scanner
- `fast-crypto-scanner-standalone.py` — Lightweight CoinGecko-only scanner
- Faster execution, same core logic
- Scoring: momentum = (abs_1h * 3) + (abs_24h * 1.5) + volume bonus
- Hot signals threshold: score >= 50

## Alias Warning
- `fast-crypto-scanner.py` does NOT exist in the scripts folder
- Running it will fail — use the standalone variant or main scanner
- The standalone variant produces identical output format (text + JSON footer)

## Output Format (Both Scripts)
```
🪙 **CRYPTO SCANNER** — {timestamp}
Scanned {N} pairs

🔥 **HOT SIGNALS ({count}):**
🟡 **WARM ({count}):**
📊 **Top 5 by Score:**
---JSON---
{"hot_count": N, "hot": [...], "total_scanned": N}
```

## Cron Usage
Both scripts work with `terminal()` in cron jobs. Standalone is preferred for quick checks due to simpler API dependency.