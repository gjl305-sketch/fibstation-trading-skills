# OmniRoute Key Rotation Procedure

## Prerequisites

- Management key (`oma_live_...`) with `manage` scope
- OmniRoute gateway accessible at `http://127.0.0.1:20128`
- Never paste key values into chat

## Steps

### 1. Revoke Exposed Key
```bash
curl -X DELETE http://127.0.0.1:20128/api/keys/{key_id} \
  -H "Authorization: Bearer $OMNIROUTE_MANAGEMENT_KEY"
```
Verify: `GET /api/keys` should not list the revoked key.

### 2. Create Scoped Key
```bash
curl -X POST http://127.0.0.1:20128/api/keys \
  -H "Authorization: Bearer $OMNIROUTE_MANAGEMENT_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "fib0-agui-server",
    "key": "sk-f0c...",
    "scopes": ["policy:auto-best-free"],
    "allowedModels": ["auto/best-free"],
    "allowedCombos": ["static-best-free"],
    "dailyUsageLimitUsd": 0.50,
    "weeklyUsageLimitUsd": 2.00,
    "monthlyUsageLimitUsd": 10.00,
    "usageLimitEnabled": true,
    "disableNonPublicModels": true
  }'
```

### 3. Set Budget
```bash
curl -X POST http://127.0.0.1:20128/api/usage/budget \
  -H "Authorization: Bearer $OMNIROUTE_MANAGEMENT_KEY" \
  -H "Content-Type: application/json" \
  -d '{"apiKeyId": "{key_id}", "dailyLimitUsd": 0.50, "weeklyLimitUsd": 2.00, "monthlyLimitUsd": 10.00}'
```

### 4. Persist Key Locally
Write key value to `omni_keys.env` (never chat):
```
FIB0_AGUI_API_KEY=sk-f0c...
HERMES_OVERSEER_API_KEY=sk-f0c...
```

### 5. Update .env
Replace `OMNIROUTE_API_KEY` in trading `.env` with the new FIB0 key.

### 6. Verify
- Old key: should return HTTP 400 or 401
- New key: `curl http://127.0.0.1:20128/v1/chat/completions` with FIB0 key should work
- Check `GET /api/combos` returns only `static-best-free` for FIB0 key
- Check `GET /api/usage/budget` shows correct caps

## Notes
- The API masks key values in responses. Generate explicit values and persist them.
- `dailyUsageLimitUsd` must be set via `/api/usage/budget` POST after key creation.
- The management key (`oma_live_...`) must NOT be used for daily inference.
