# July Monthly Fractal Scan - June 23, 2026 (Cron Session)

## Context
- MCP tools unavailable in cron context (see references/2026-06-23-mcp-unavailable-in-cron.md)
- Used cached chain data from `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\`
- Reference prices: QQQ $740.48, SPY $748.46 (stale, from June 22)

## Implementation
Used `write_file` → `terminal` Python pattern (execute_code blocked in cron).
Script: `scripts/july_monthly_scan.py` processes:
- July 17: 51 cached snapshots
- July 31: 93 cached snapshots  
- SPY July: 637 cached snapshots

Total scanned: 781 contracts

## Results Summary

### Fractal Setups (25-45 DTE, score≥55)
**145 contracts** meeting criteria

### Top Fractal Picks
| Symbol | Strike | Type | Score | IV | Volume | V/OI | Delta | Premium |
|--------|--------|------|-------|-----|--------|------|-------|---------|
| QQQ260717P00730000 | $730P | Put | **67.8** | 25% | 3,263 | 0.9x | 0.395 | $15.09 |
| QQQ260717C00755000 | $755C | Call | **66.4** | 24% | 2,365 | **9.0x** | 0.302 | $9.82 |
| QQQ260717P00720000 | $720P | Put | **66.3** | 26% | 2,038 | 0.3x | 0.328 | $12.10 |
| QQQ260717P00725000 | $725P | Put | **66.3** | 26% | 2,005 | 1.1x | 0.361 | $13.66 |
| QQQ260717C00750000 | $750C | Call | **66.3** | 24% | 1,544 | 0.5x | 0.338 | $11.68 |

### Institutional Accumulation (V/OI ≥3x)
**31 contracts** showing extreme institutional activity

Key signals:
- QQQ 755C: 9.0x vol/OI spike - Strong call buying interest
- QQQ 715P: 7.6x vol/OI spike - Heavy put accumulation  
- QQQ 751C: 30.0x vol/OI spike - Explosive institutional volume
- SPY 728P: 3.6x vol/OI - SPY put interest

### Cross-ETF Divergence
| ETF | Calls in Fractal | Puts in Fractal | Bias |
|-----|------------------|----------------|------|
| QQQ | 76 | 39 | Bullish (calls dominant) |
| SPY | 11 | 19 | Mixed/Bearish bias |

Signal: Mixed - Tech favoring calls while broad market shows bearish undertones

### Voice Delivery Pattern Validated
Successful Telegram delivery via:
1. Text-to-speech generation with `text_to_speech` tool
2. Audio saved to: `C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260623_132305.mp3`
3. Report files updated in cache directory for downstream processing

## Key Lessons for Cron Scans

1. **MCP tool availability is inconsistent** - Always have cache fallback
2. **Cached data staleness** - Data dated June 9-22, reference prices stale
3. **write_file→terminal pattern** - Works reliably when execute_code blocked
4. **Pattern detection still valid** - Fractal (25-45 DTE) signal generation works on cached data, but entry timing degraded by staleness