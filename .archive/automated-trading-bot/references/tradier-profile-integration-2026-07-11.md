# Tradier Profile Integration (2026-07-11)

## Overview
New 4th Hermes profile added for Tradier brokerage (options flow + equity).

## Profile Details
| Attribute | Value |
|-----------|-------|
| Profile name | `tradier` |
| Role | Tradier brokerage — options flow scanning, equity execution |
| Brokers | Tradier API |
| Telegram | @Hermetrading_bot (via hermes-trading) |
| MCP servers | All 7 (alpaca, chrome-devtools, mcp-time, moomoo, ruflo, tradier, copilotkit) |

## .env Configuration
```bash
TELEGRAM_BOT_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TELEGRAM_ALLOWED_USERS=8219703246
TELEGRAM_HOME_CHANNEL=8219703246
GITHUB_TOKEN=REPLACE_WITH_GITHUB_TOKEN
TRADIER_TOKEN=REPLACE_WITH_TRADIER_TOKEN
TRADIER_ACCOUNT_ID=VA80592611
```

## Telegram Bot
Uses the same `@Hermetrading_bot` token as `hermes-trading` profile — consolidated to single bot for equity+crypto+tradier alerts.

## xAI Voice Agent Cron
Equity schedule: `*/5 4-20 * * 1-5` (every 5 min, 4AM-8PM ET Mon-Fri)
Script: `xai_simple_voice_agent.py`

## Tradier MCP Tools
| Tool | Purpose |
|------|---------|
| `mcp_tradier_get_account_balance()` | Equity, cash, buying power |
| `mcp_tradier_get_positions()` | Current holdings with P&L |
| `mcp_tradier_get_quotes(symbols)` | Real-time bid/ask/last |
| `mcp_tradier_get_option_chain(symbol)` | Full option chain |
| `mcp_tradier_get_option_expirations(symbol)` | Available dates |
| `mcp_tradier_get_historical_prices(symbol)` | OHLCV data |
| `mcp_tradier_get_orders(status)` | Order history |
| `mcp_tradier_get_watchlists()` | Custom watchlists |
| `mcp_tradier_place_equity_order()` | Stock buy/sell |
| `mcp_tradier_place_option_order()` | Options buy/sell |

## personal.md (SOUL.md)
Created at `agents/tradier/personal.md` with full trading rules, Ross scalper adaptation, options momentum strategy, and logging requirements.

## Key Integration Points
1. **Multi-broker stream**: `multi_broker_stream.py` includes Tradier SSE alongside Alpaca WS and Moomoo L2
2. **Options scanner**: `options-momentum-scanner-v4.py` scans Tradier options chain
3. **Insider pulse**: `insider_pulse_engine.py` collects Tradier unusual options flow
4. **Voice agent**: Reads Tradier positions via FiboStation API

## Related Skills
- `automated-trading-bot` → `references/profile-architecture-2026-07-11.md`
- `momentum-scalping-strategy` → `references/xai-voice-momentum-integration-2026-07-11.md`