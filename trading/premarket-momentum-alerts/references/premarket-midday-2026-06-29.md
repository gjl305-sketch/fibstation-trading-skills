# Midday Market Momentum Scan — 2026-06-29 (Monday)

**Time:** 11:34 AM ET | **Market:** Open (11:34 AM ET, closes 4 PM ET)  
**Scanner status:** Silent (outside 4-10 AM ET window) → used **Alpaca MCP fallback**

## Fallback Sequence Used

```
get_clock() → get_market_movers(top=20) → filter common stocks →
get_stock_snapshot(10 candidates) → yfinance float → get_news(catalysts) →
score → format → text_to_speech → Telegram Bot API delivery
```

## Scan Results

### Top Gainers (filtered, no warrants)

| Symbol | Price | Change | Daily Vol | Prev Vol | Vol Ratio | Float | Score |
|--------|-------|--------|-----------|----------|-----------|-------|-------|
| **UPC** | $12.90 | +359% | 172,936 | 100* | 1,729x | **0.49M** | 90 |
| **TNMG** | $1.12 | +130% | 1,229,491 | 1,362 | 903x | **1.9M** | 85 |
| **DCOY** | $9.90 | +68% | 28,372 | 300 | 95x | **0.53M** | 85 |
| **AZI** | $2.72 | +47% | 104,380 | 5,574 | 19x | 1.7M | 70 |
| **NNBR** | $4.05 | +47% | 488,676 | 21,776 | 22x | 34.2M | 35 |
| **LGCL** | $1.06 | +47% | 124,257 | 11,295 | 11x | 41.1M | 30 |
| **ZCMD** | $1.52 | +404% | 94,171 | 358,297 | 0.3x | 0.03M | 60 |

*\*UPC prev close was from Jun 17 (very stale, 1 trade)*

### Catalysts Identified

| Symbol | Catalyst | Source |
|--------|----------|--------|
| **DCOY** | $21M private placement financing at $5.91/share | Benzinga |
| **TNMG** | Keychron Orca Echo topped ¥300M GMV in 5 days — crowdfunding record | Benzinga |
| **UPC** | Mentioned in broader market summary as "in focus" — no specific catalyst | Benzinga |

### Top 3 Quality Setups

#### #1 DCOY — Score 85
- $9.90 (+68%), 0.53M float, 95x volume
- Strongest catalyst ($21M PIPE at $5.91 = institutional confidence)
- Entry: $9.90 (505 shares), Stop: $9.55 (-3.5%), T1: $10.69, T2: $10.89, T3: $11.39
- ⚠️ Spread wide (8.41/10.39) — limit orders recommended

#### #2 TNMG — Score 85
- $1.12 (+130%), 1.9M float, 903x volume
- Specific product catalyst (Keychron record)
- Entry: $1.12 (4,464 shares), Stop: $1.08, T1: $1.21, T2: $1.23, T3: $1.28
- Active volume, reasonable spread

#### #3 UPC — Score 90 (caveated)
- $12.90 (+359%), 0.49M float, 1,729x volume
- No specific catalyst, stale prev price data, extremely wide spread (11.26/14.79)
- Riskier entry — not recommended without catalyst confirmation

## Delivery
- **Text:** ✅ Bot API `sendMessage` — delivered
- **Voice:** ✅ edge-tts (Gemini TTS quota exhausted → edge-tts fallback) → Bot API `sendVoice` multipart — delivered
- **Verification:** ✅ Ad-hoc script confirmed all 3 delivery channels operational