# 4-Agent Trading Architecture — Deployed 2026-06-27

## Profiles Created/Updated

| Agent | Profile | Account | Asset | Telegram Bot | Config File |
|-------|---------|---------|-------|-------------|------------|
| alpaca-stocks | hermes-trading | Alpaca paper/live | Equities | @Hermetrading_bot | profiles/hermes-trading/config.yaml |
| alpaca-crypto | alpaca-crypto (NEW) | Alpaca paper/live | Crypto | @AlpacaCryptoBot (NEEDS CREATION) | profiles/alpaca-crypto/config.yaml |
| moomoo-stocks | moomoo (NEW) | Moomoo OpenD | Equities | @MoneyMakingMoo_Bot | profiles/moomoo/config.yaml |
| moomoo-crypto | moomoo (shared) | Moomoo OpenD | Crypto | @MoneyMakingMoo_Bot | profiles/moomoo/config.yaml |
| `profiles/moomoo/config.yaml` | Moomoo gateway config with @MoneyMakingMoo_Bot token |
## Files Created

| Path | Content |
|------|---------|
| `profiles/moomoo/config.yaml` | Moomoo gateway config with @MoneyMakingMoo_Bot token |
| `profiles/alpaca-crypto/config.yaml` | Alpaca crypto gateway config with placeholder token |
| `agents/alpaca-stocks/personal.md` | Equity scalping identity, primary: ross-scalper.py |
| `agents/alpaca-crypto/personal.md` | Crypto 24/7 identity, primary: crypto-momentum-scalper.py |
| `agents/moomoo-stocks/personal.md` | Moomoo equity identity, Moomoo SDK orders |
| `agents/moomoo-crypto/personal.md` | Moomoo crypto identity, shares profile with moomoo-stocks |
| `shared/universal/prefill_boot.md` | Universal bootstrap with [AGENT_NAME] placeholders |
| `skills/productivity/market-timestamp-calendar/SKILL.md` | Session detection + market calendar skill |

## Skills Created/Updated

| Skill | Action | Reason |
|-------|--------|--------|
| `market-timestamp-calendar` (productivity) | CREATED | Session detection for all agents |
| `multi-agent-gateway-architecture` (devops) | CREATED | Umbrella for the multi-profile pattern |
| `hermes-bootstrap-maintenance` (devops) | UPDATED | Added moomoo + alpaca-crypto to profile table |
| `self-improving-agent` | UPDATED | Added multi-agent gateway verification step (11) |
| `momentum-scalping-strategy` (trading) | UPDATED | Extended hours rule + weekend crypto rule burned in |

## Dashboard Updated

| Dict | Change |
|------|--------|
| AGENT_STATE | Replaced 3 legacy entries (ruflo-daemon, scanner, copilotkit) with 6 real agents |
| AGENT_INFO | All 4 trading agents + cloudforge + jarvis + hermes |
| PROFILE_GATEWAYS | Added moomoo, alpaca-crypto, jarvis |
| /api/agui/info portfolios | Changed from [alpaca, moomoo-paper, moomoo-live] to [alpaca-stocks, alpaca-crypto, moomoo-stocks, moomoo-crypto] |

## Still Needs Done

1. Create @AlpacaCryptoBot via @BotFather → insert token into `profiles/alpaca-crypto/config.yaml`
2. Add all bots to shared Telegram channel 
3. Start gateways: `hermes gateway start --profile moomoo`, `hermes gateway start --profile alpaca-crypto`
4. Copy skills from root to moomoo and alpaca-crypto profiles if needed