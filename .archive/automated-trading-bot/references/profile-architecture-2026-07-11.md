# Hermes Profile Architecture (2026-07-11)

## 4 Profiles, 3 Brokers

| Profile | Role | Brokers | Telegram Bot |
|---------|------|---------|--------------|
| `default` | Hermes-Overseer (CLI orchestration) | Alpaca + Moomoo + Tradier | @windowhermes_bot (Hermes Prime) |
| `hermes-trading` | Alpaca equity + crypto | Alpaca | @Hermetrading_bot |
| `moomoo` | Moomoo L2 confirm → Alpaca execution | Moomoo + Alpaca | @MoneyMakingMoo_Bot |
| `tradier` | Tradier brokerage (options/equity) | Tradier | @Hermetrading_bot |

## Key Changes (2026-07-11)

1. **Profile count corrected**: 4 profiles (not 3, not 6) — `default`, `hermes-trading`, `moomoo`, `tradier`
2. **hermes-trading handles BOTH equity and crypto** via single Alpaca connection
3. **Tradier profile added** for options flow + equity via Tradier brokerage API
4. **Telegram bots consolidated**: `@Hermetrading_bot` handles both equity and crypto alerts for hermes-trading
5. **All 4 profiles have xAI voice agent cron jobs** (every 5 min market hours, 15 min weekends)

## MCP Server Config
All 4 profiles have these 7 MCP servers configured:
- alpaca, chrome-devtools, mcp-time, moomoo, ruflo, tradier, copilotkit

## Cron Jobs (from xai_cron_jobs.json)
- Equity: `*/5 4-20 * * 1-5` on all 4 profiles
- Crypto weekends: `*/15 * * * 6,0` on default profile (covers all since they share Alpaca crypto)