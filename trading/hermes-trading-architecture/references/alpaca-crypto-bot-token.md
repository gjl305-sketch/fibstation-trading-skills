# Alpaca Crypto Bot Token Configuration (2026-06-28)

## Token
```
REPLACE_WITH_TELEGRAM_BOT_TOKEN
```

## Profile Config Location
`~/.hermes/profiles/alpaca-crypto/config.yaml`

## Key Config Section
```yaml
telegram:
  token: "REPLACE_WITH_TELEGRAM_BOT_TOKEN"
  allowed_chats: ''
  channel_prompts: {}
  extra:
    rich_messages: true
```

## Verification Commands
```bash
# Check token in config
grep -A2 "token:" ~/.hermes/profiles/alpaca-crypto/config.yaml

# Test telegram send (after gateway restart)
hermes telegram send --profile alpaca-crypto "test from alpaca-crypto"

# Verify dashboard shows agent
curl -s http://127.0.0.1:8767/api/agents | jq '.["alpaca-crypto"]'
```

## Notes
- User provided token directly — **avoid modifying Telegram token configs in YAML** (known config file issues)
- Bot handle: @AlpacaCrypto_Bot
- Gateway restart required after token change
- Crypto runs 24/7 with full weekend sizing