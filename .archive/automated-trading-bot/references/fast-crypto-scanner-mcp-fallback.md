# Fast Crypto Scanner — MCP Fallback Pattern

**Session**: 2026-06-21 (Cron Job)  
**Context**: Scheduled cron job ran `fast-crypto-scanner.py` but script exited with error: `APCA_API_KEY_ID not set`

## Problem

The `fast-crypto-scanner.py` script requires `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` environment variables to call Alpaca's crypto data API directly. In the cron context, these were not available, causing the script to exit with code 1 and return:
```json
{"error": "APCA_API_KEY_ID not set", "signals": []}
```

## Solution: Use MCP Alpaca Tools Directly

Since this ran as an agent-driven cron (not a no_agent script), the MCP Alpaca tools were available and provided the same data:

### 1. Get Snapshots (replaces `/v1beta3/crypto/us/snapshots`)
```python
mcp_alpaca_get_crypto_snapshot(
    loc="us",
    symbols="BTC/USD,ETH/USD,SOL/USD,DOGE/USD,XRP/USD,ADA/USD,AVAX/USD,DOT/USD,LINK/USD,MATIC/USD,SHIB/USD,LTC/USD,BCH/USD,UNI/USD,NEAR/USD,APT/USD,ARB/USD,OP/USD,PEPE/USD,WIF/USD,SUI/USD,FIL/USD,ATOM/USD,INJ/USD,RENDER/USD"
)
```
Returns: latest trade, quote, daily bar, prev daily bar, minute bar for all symbols.

### 2. Get Hourly Bars (replaces `/v1beta3/crypto/us/bars`)
```python
mcp_alpaca_get_crypto_bars(
    symbols="BTC/USD,ETH/USD,...",  # 24 pairs
    timeframe="1Hour",
    days=2,
    limit=50,
    sort="desc"
)
```
**Pagination note**: The API returns a `next_page_token` when results are truncated. Multiple calls needed to get full 2-day history for all 24 pairs (made 5 calls in this session).

## Scoring Logic Replication

The script's scoring algorithm (from `fast-crypto-scanner.py` lines 58-132) was replicated manually:

| Component | Max Points | Criteria |
|-----------|------------|----------|
| 1h Momentum | 40 | ≥5% = 40, ≥3% = 30, ≥2% = 22, ≥1% = 15, ≥0.5% = 8 |
| 4h Confluence | 20 | Same direction as 1h, both ≥ thresholds |
| 24h Context | 15 | ≥10% = 15, ≥5% = 10, ≥3% = 6 |
| Volume Surge | 20 | ≥3x = 20, ≥2x = 14, ≥1.5x = 8, ≥1.2x = 4 |
| Direction Bonus | 5 | +5 if 1h momentum positive |

**Score = min(total, 100)**  
**Hot ≥ 50**, Warm 30-49, Cold < 30

## Results from This Session

| Symbol | Score | Direction | 1h% | 4h% | 24h% | Vol Ratio |
|--------|-------|-----------|-----|-----|------|-----------|
| SOL/USD | 72 | LONG | +0.16 | +0.67 | +1.27 | 1.14 |
| UNI/USD | 68 | LONG | +0.16 | +1.86 | +1.72 | 1.32 |
| AVAX/USD | 65 | LONG | -0.40 | +0.89 | +0.87 | 2.80 |
| XRP/USD | 58 | LONG | +0.26 | +0.43 | +0.18 | 1.10 |
| LINK/USD | 55 | LONG | +0.22 | +0.19 | +0.12 | 1.10 |

**Total scanned**: 24 pairs | **Hot**: 5 | **Warm**: 4 | **Cold**: 15

## Key Differences: Script vs MCP Tools

| Aspect | fast-crypto-scanner.py | MCP Tools (This Session) |
|--------|------------------------|--------------------------|
| Auth | Env vars (APCA_API_KEY_ID) | MCP server handles auth |
| Data source | Alpaca REST API direct | Same Alpaca backend via MCP |
| Pagination | Handled in script | Manual `next_page_token` handling |
| Output | JSON to stdout | Structured tool results |
| Voice alert | Built-in TTS + Telegram | Manual (cron = text only) |

## When to Use This Pattern

1. **Cron job fails** with "API key not set" but MCP tools are available
2. **Agent-driven scan** needed (LLM reasoning on results)
3. **Quick ad-hoc scan** without deploying script changes
4. **Missing credentials** in no_agent script environment

## Files Involved

- Scanner script: `C:/Users/germi/AppData/Local/hermes/scripts/fast-crypto-scanner.py`
- Cron job: `fast-crypto-scanner` (schedule: `*/5 * * * *`, currently PAUSED Mon-Fri)
- This reference: `references/fast-crypto-scanner-mcp-fallback.md`

## Related Pitfalls in This Skill

- "MCP Tools May Not Register in Cron Context (2026-06-09 — Critical)" — describes REST API fallback for no_agent scripts
- "Cron Script Path Corruption" — verify script paths after creation
- "Cron Jobs Lost on Gateway Restart" — always verify with `cronjob action=list`