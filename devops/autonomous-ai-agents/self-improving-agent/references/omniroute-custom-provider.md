# OmniRoute as Custom Provider in Model Catalog

## When to Use
- User wants OmniRoute available as a **provider picker option** in Hermes, NOT as the global routing layer
- Primary provider (OpenRouter) remains the default; OmniRoute is an alternative for specific tasks
- Need to preserve existing config while adding local gateway capability

## Pattern: Model Catalog Entry (Not Base URL Override)

### ❌ Wrong Approach — Global Base URL Override
```yaml
# This replaces ALL traffic with OmniRoute — not what user asked for
model:
  provider: openrouter
  base_url: 'http://localhost:20128/v1'  # ALL requests go through OmniRoute
  default: auto
```

### ✅ Correct Approach — model_catalog Entry
```yaml
# Primary provider unchanged
model:
  provider: openrouter
  base_url: https://openrouter.ai/api/v1
  default: openai/gpt-4.1-mini

# OmniRoute added as selectable option
model_catalog:
  enabled: true
  providers:
    omniroute:
      name: "OmniRoute (Local)"
      base_url: "http://localhost:20128/v1"
      api_key_env: "OMNIROUTE_API_KEY"   # or api_key: "sk-..." for direct embed
      models:
        - "auto"
        - "auto/coding"
        - "auto/fast"
        - "auto/cheap"
        - "auto/offline"
        - "auto/smart"
      description: "OmniRoute local gateway — 237 providers, RTK+Caveman compression, auto-fallback"
  ttl_hours: 24
  url: https://hermes-agent.nousresearch.com/docs/api/model-catalog.json
```

## Implementation Steps

### 1. Create API Key in OmniRoute Database
```python
import sqlite3, secrets, hashlib, os
db = os.path.join(os.environ['USERPROFILE'], '.omniroute', 'storage.sqlite')
conn = sqlite3.connect(db)
cur = conn.cursor()
key = "omni_" + secrets.token_urlsafe(32)
key_hash = hashlib.sha256(key.encode()).hexdigest()
prefix = key[:12]
cur.execute("""
    INSERT INTO api_keys (id, name, key, key_hash, key_prefix, created_at, allowed_models, is_active, no_log, auto_resolve)
    VALUES (?, ?, ?, ?, ?, datetime('now'), ?, 1, 1, 1)
""", (f"key_{secrets.token_urlsafe(16)}", "Hermes Local Integration", key, key_hash, prefix,
      '["auto", "auto/coding", "auto/fast", "auto/cheap", "auto/offline", "auto/smart"]'))
conn.commit()
print(f"API Key: {key}")  # Save to .env
```

### 2. Add OMNIROUTE_API_KEY to Hermes .env
```
OMNIROUTE_API_KEY=REPLACE_WITH_OMNIROUTE_API_KEY
```

### 3. Update All Profile config.yaml Files
For each profile (default, hermes-trading, moomoo, etc.):
- Keep `model.provider: openrouter` and `model.base_url: https://openrouter.ai/api/v1`
- Add `model_catalog.providers.omniroute` block as shown above

### 4. Restart Hermes Gateway (from outside gateway process)
```bash
hermes gateway restart
```

## User Experience

| Action | Result |
|--------|--------|
| Open provider picker | Sees "OmniRoute (Local)" alongside OpenRouter, Anthropic, etc. |
| Select OmniRoute (Local) | Requests route to `http://localhost:20128/v1` with API key from env |
| Dashboard | `http://localhost:20128` — manage free/paid providers, routing strategies |
| Default behavior | Unchanged — still uses OpenRouter unless user explicitly picks OmniRoute |

## Key Distinctions

| Aspect | Global Override | Model Catalog Entry |
|--------|-----------------|---------------------|
| Default traffic | ALL via OmniRoute | Via OpenRouter (unchanged) |
| User must know | Nothing — invisible | Must select in picker |
| Reversibility | Edit config + restart | Just pick different provider |
| Multi-profile | Must update all | Same — update all profiles |
| .env variable | Not needed | `OMNIROUTE_API_KEY` required |

## Troubleshooting

| Issue | Fix |
|-------|-----|
| OmniRoute not in picker | Verify `model_catalog.enabled: true` and `omniroute:` block exists |
| Auth error | Check `OMNIROUTE_API_KEY` in `.env` matches DB `api_keys.key` |
| Container unhealthy | `docker logs omniroute` — usually port conflict or DB lock |
| Picker shows but fails | Container not running or port 20128 blocked |
| Default provider changed | Verify `model.base_url` still points to `openrouter.ai` |

## Related Files
- `references/omniroute-docker-deployment.md` — Docker deployment details
- `references/omniroute-provider-auth.md` — OpenRouter provider ID mapping

---

*Session: 2026-07-11 — User provided OmniRoute key `REPLACE_WITH_OMNIROUTE_API_KEY...`, wanted it as custom provider in picker, not global override. Configs restored to prior state with model_catalog entry added.*