# Settings/Config API

## Endpoints (hermes-trading.gjl305.workers.dev)

```
GET  /api/settings              — Current config (providers, AI models, features)
PUT  /api/settings/providers    — Update provider API keys
PUT  /api/settings/ai-models    — Update AI model configuration
POST /api/settings/features     — Toggle feature flags
GET  /api/settings/features     — List all features
POST /api/settings/test-connection — Test provider connectivity
```

## Supported Providers

**Trading:** alpaca, tradier, binance, kraken
**AI Models:** openrouter, anthropic, openai, groq, deepseek, cloudflare, xai

## AI Model Fallback Order (user preference, no Claude)

1. openrouter: xiaomi/mimo-v2.5 [DEFAULT]
2. openrouter: xiaomi/mimo-v2.5-pro
3. openrouter: openrouter/owl-alpha
4. openrouter: deepseek/deepseek-v4-flash
5. cloudflare: @cf/moonshotai/kimi-k2.6
6. xai: xai/grok-4.3
7. xai: xai/grok-4.20-multi-agent-0309

## D1 Schema

Settings table uses `category` + `key` columns (no UNIQUE constraint on key to allow multiple models per provider):

```sql
CREATE TABLE settings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  category TEXT NOT NULL,
  key TEXT NOT NULL,
  value TEXT,
  metadata TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_settings_category ON settings(category);
```

## Example: Add AI Model

```bash
curl -X PUT https://hermes-trading.gjl305.workers.dev/api/settings/ai-models \
  -H "Content-Type: application/json" \
  -d '{"provider":"openrouter","model":"xiaomi/mimo-v2.5","isDefault":true}'
```

## Example: Toggle Feature

```bash
curl -X POST https://hermes-trading.gjl305.workers.dev/api/settings/features \
  -H "Content-Type: application/json" \
  -d '{"name":"crypto-streaming","enabled":true}'
```

## Pitfalls

- AI model key uses `provider:model` format to allow multiple models per provider
- GET responses mask API keys (return empty string for unconfigured, **** for configured)
- Settings persist in D1 — survives worker restarts
- Features list is hardcoded in settings route; add new features there
