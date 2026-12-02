# Cloudflare Workers AI — Hermes Provider Integration Playbook

> Verified 2026-07-20 against account `b81f9a757027f0df00c6826eced73c8c` (jprofitxx).
> Verified 2026-07-21: actual account model catalog (61 models, NOT all docs models), Gemini reasoning token trap, OmniRoute key_value pre-existing cloudflare providers.
> Token format pitfall encountered: user pasted profile name "jprofitxx" as the token, which Cloudflare rejected with `code: 6111 "Invalid format for Authorization header"`. The real token format is `cfat_<40+char hex>`. Capture the full recovery path so the next session doesn't repeat the same loop.

---

## 1. Token & Account Format

**Account ID** — 32-hex characters. Find at:
- https://dash.cloudflare.com → right sidebar of any zone or Workers page
- NOT the `cfut_<uuid>` style identifier — that's an internal Cloudflare handle, not the API account ID

Example (real): `b81f9a757027f0df00c6826eced73c8c`

**API Token** — `cfat_<40+ hex chars>`. Create at:
- https://dash.cloudflare.com/profile/api-tokens → Create Token
- Use the **"Edit Cloudflare Workers"** template, OR
- Custom token with at minimum: `Workers AI: Read`, `Workers AI: Write`, `Account: Read`

Example (real): `REPLACE_WITH_CLOUDFLARE_API_TOKEN`

The `cfat_` prefix means **Account API Token** (newer format, scoped to one account). Older `cf-...` style was User API Token (global across all accounts).

---

## 2. Verification Sequence (run BEFORE trusting inference works)

```bash
ACCT="<32-hex-account-id>"
TOKEN="<cfat_...token>"

# Step 1: Token verify (header validation + status)
curl -s -X GET "https://api.cloudflare.com/client/v4/accounts/${ACCT}/tokens/verify" \
  -H "Authorization: Bearer ${TOKEN}"
# Expected: {"result":{"id":"...","status":"active"},"success":true,...}
# If success:false here, do NOT proceed — token is bad.

# Step 2: Inference test (Workers AI)
curl -s -X POST "https://api.cloudflare.com/client/v4/accounts/${ACCT}/ai/run/@cf/meta/llama-3.1-8b-instruct" \
  -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"hi"}],"max_tokens":10}'
# Expected: {"result":{"response":"...hello..."},"success":true}
# If "Authentication error" with code:10000 but Step 1 succeeded → IP allowlist issue.
```

---

## 3. Failure Mode Decoder

| HTTP | Code | Message | Root cause | Fix |
|------|------|---------|------------|-----|
| 400 | 6003 | `Invalid format for Authorization header` | Token string isn't a valid format (truncated, wrong prefix, has extra spaces/labels) | Re-paste the literal token from the dashboard. Token must be `cfat_<40+ chars>` or older `cf-...` style. Profile nicknames like "jprofitxx" are NOT tokens. |
| 400 | 1000 | `Invalid API Token` | Token string itself is malformed (wrong chars, wrong length) | Re-create the token in the dashboard. Don't paste a token description/name. |
| 403 | 9109 | `Cannot use the access token from location: <ip>` | Token has IP allowlist, your current IP isn't on it | Add your IP to the token's IP filter, or disable IP filter entirely. |
| 403 | 10000 | `Authentication error` on `/ai/run/*` | Same IP restriction, just on the inference endpoint instead of the verify endpoint | Same as 9109 — fix IP allowlist. |
| 400 | 7003 | `Could not route to /client/v4/accounts/<id>/...` | Account ID is wrong format or doesn't match the token | Use the 32-hex account ID. The `cfut_<uuid>` identifier from the dashboard URL is NOT the API account ID — extract the 32-hex one from the right sidebar of any Workers/Zone page. |

---

## 4. IP Allowlist Recovery Playbook

If `/tokens/verify` succeeds but `/ai/run/*` returns `code:10000`:

1. Get your current IP: `curl -s https://api.ipify.org` (returns 50.x.x.x typically for residential)
2. Go to https://dash.cloudflare.com/profile/api-tokens
3. Click the token name → **Edit**
4. Scroll to **IP Address Filtering** under "Permissions"
5. Either:
   - Set to **"All IPs - Allow"** (simplest, less secure)
   - Set to **"Restrict to specific IPs"** and add your current IP
6. Click **Save** → **Continue to summary** → **Save**
7. Re-test with Step 2 from the verification sequence above

---

## 5. Wiring Into Hermes

### `.env` (add at end)
```bash
CLOUDFLARE_ACCOUNT_ID=<32-hex>
CLOUDFLARE_API_TOKEN=<cfat_...>
CLOUDFLARE_AI_BASE_URL=https://api.cloudflare.com/client/v4/accounts/<32-hex>/ai/v1
```

### `config.yaml` top-level model (primary)
```yaml
model:
  provider: openai-api
  base_url: ${CLOUDFLARE_AI_BASE_URL}
  api_key: ${CLOUDFLARE_API_TOKEN}
  default: "@cf/meta/llama-3.3-70b-instruct-fp8-fast"

fallback_providers: '["cloudflare/moonshotai-kimi-k3","xiaomi/mimo-v2.5"]'
```

### `config.yaml` custom_providers (for picker routing)
```yaml
custom_providers:
  - name: "Cloudflare Workers AI"
    api_key: "${CLOUDFLARE_API_TOKEN}"
    base_url: "https://api.cloudflare.com/client/v4/accounts/${CLOUDFLARE_ACCOUNT_ID}/ai/v1"
    model: "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
```

### Multi-profile sync
The `.env` is shared across all profiles, so `CLOUDFLARE_*` vars are available everywhere automatically. The `config.yaml` changes need to be applied to each profile that should use Cloudflare:
```bash
for profile in default hermes-trading moomoo tradier; do
  echo "Patching profile: $profile"
  # add custom_providers entry to ~/.hermes/profiles/$profile/config.yaml
done
```

---

## 6. Wiring Into OmniRoute (sidecar gateway)

OmniRoute's `server.env` reads provider keys automatically when their names match standard patterns. Add Cloudflare keys:

```bash
cat >> ~/.omniroute/server.env << 'EOF'

# Cloudflare AI Provider
CLOUDFLARE_ACCOUNT_ID=<32-hex>
CLOUDFLARE_API_TOKEN=<cfat_...>
CLOUDFLARE_BASE_URL=https://api.cloudflare.com/client/v4/accounts/<32-hex>/ai/v1
EOF
```

Then restart OmniRoute: `docker restart omniroute`. The `cloudflare` provider should now appear in the OmniRoute dashboard at http://localhost:20128/dashboard.

**OmniRoute pre-loads Cloudflare providers automatically** (verified 2026-07-21 on `b81f9a757027f0df00c6826eced73c8c`):
- `cloudflare-workers-ai` — direct Workers AI access
- `cloudflare-ai-gateway` — routes through AI Gateway

Check the `key_value` table in `~/.omniroute/storage.sqlite`:
```python
import sqlite3, json
conn = sqlite3.connect(r'C:\Users\germi\.omniroute\storage.sqlite')
cur = conn.cursor()
cur.execute("SELECT key, value FROM key_value WHERE LOWER(key) LIKE '%cloud%'")
for k, v in cur.fetchall(): print(k, str(v)[:80])
```
You'll see `cloudflare-workers-ai` and `cloudflare-ai-gateway` already configured with model cost tables even before you touch anything.

**Trap: cannot add new provider to OmniRoute via SQLite INSERT** (verified 2026-07-21):
- Inserting a row into `provider_connections` and `provider_nodes` tables (provider='cloudflare', api_key set, is_active=1) does NOT make it routable
- After `docker restart omniroute`, requests for the new provider still return: `{"error":{"message":"No active credentials for provider: cloudflare","type":"invalid_request_error","code":"model_not_found"}}`
- OmniRoute's runtime reads a different source for active providers — must add via the dashboard UI at http://localhost:20128/dashboard (Providers section), not via SQLite
- I do not have admin auth to the dashboard; user must add manually
- **Workaround**: the `cloudflare-workers-ai` and `cloudflare-ai-gateway` providers are already in OmniRoute's catalog and auto-load with the token env vars — no manual UI step needed if you route to those names. Set the API key in the dashboard for them and they work.

**To use Cloudflare models via OmniRoute from Hermes**:
```yaml
# config.yaml
model:
  provider: custom  # route through OmniRoute
  base_url: http://127.0.0.1:20128/v1
  api_key: <omni-api-key>
  default: "cloudflare-workers-ai/@cf/moonshotai/kimi-k2.7-code"
```

---

## 7. Known Models (as of 2026-07-21)

**CRITICAL**: The Cloudflare docs at https://developers.cloudflare.com/workers-ai/models/ list hundreds of models, but a given account only sees a subset. The published docs are NOT authoritative for what's available on your specific account. Always query the live catalog first.

**Discover what's actually available on this account**:
```bash
ACCT="<32-hex>"
TOKEN="<cfat_...>"
curl -s "https://api.cloudflare.com/client/v4/accounts/${ACCT}/ai/models/search?per_page=100" \
  -H "Authorization: Bearer ${TOKEN}" | python -c "
import json, sys
d = json.load(sys.stdin)
for m in d.get('result', []):
    print(m.get('name'))"
```

**Verified available on account `b81f9a757027f0df00c6826eced73c8c` (2026-07-21) — 61 models total**:

Text / chat:
- `@cf/meta/llama-3.3-70b-instruct-fp8-fast` — fast general chat (verified working)
- `@cf/meta/llama-3.1-8b-instruct` — cheap chat
- `@cf/meta/llama-3.2-1b-instruct`, `@cf/meta/llama-3.2-3b-instruct` — tiny
- `@cf/meta/llama-3.2-11b-vision-instruct` — vision
- `@cf/meta/llama-4-scout-17b-16e-instruct` — Llama 4
- `@cf/moonshotai/kimi-k2.6` — Kimi K2.6 (verified working)
- `@cf/moonshotai/kimi-k2.7-code` — Kimi code-specialized, supports tool calling (verified working)
- `@cf/openai/gpt-oss-120b`, `@cf/openai/gpt-oss-20b` — OpenAI open-weight
- `@cf/qwen/qwen2.5-coder-32b-instruct` — code
- `@cf/qwen/qwen3-30b-a3b-fp8` — Qwen3
- `@cf/qwen/qwq-32b` — reasoning
- `@cf/deepseek-ai/deepseek-r1-distill-qwen-32b` — reasoning
- `@cf/mistralai/mistral-small-3.1-24b-instruct` — Mistral
- `@cf/aisingapore/gemma-sea-lion-v4-27b-it` — SEA-tuned
- `@cf/google/gemma-4-26b-a4b-it`, `@cf/google/gemma-2b-it-lora`, `@cf/google/gemma-7b-it-lora`
- `@cf/ibm-granite/granite-4.0-h-micro`

Embeddings:
- `@cf/google/embeddinggemma-300m`, `@cf/qwen/qwen3-embedding-0.6b`

Vision:
- `@cf/moondream/moondream3.1-9B-A2B` — vision model, **NOTE: requires `image` as ARRAY of base64 strings or binary, NOT a single base64 string**. Sending `"image": "<base64>"` fails with code 5006 "Type mismatch". Correct format: `"image": ["data:image/png;base64,..."]`

**Models in Cloudflare docs but NOT on this account** (verified missing 2026-07-21):
- `google/gemini-3.5-flash` — Google Gemini NOT hosted on Workers AI; use `https://generativelanguage.googleapis.com` directly or OpenRouter's `google/gemini-2.5-flash`
- `moonshotai/kimi-k3` — K3 doesn't exist on Workers AI yet; K2.6 and K2.7-code are the actual Kimi models
- `minimax/m3` — not on Workers AI; `minimax/MiniMax-M2.5` may exist on other gateways
- `@cf/meta/llama-3-8b-instruct` — DEPRECATED 2026-05-30 (returns code 5028 "Model has been deprecated"). Use `@cf/meta/llama-3.1-8b-instruct` instead.

**Trap: gemini-3.5-flash on OpenRouter returns empty content**:
When using `google/gemini-3.5-flash` via OpenRouter, the response has `content: null` because the model is a "thinking" model — it consumes the entire max_tokens budget on reasoning before generating any visible answer. Fix: use `google/gemini-2.5-flash` (non-thinking) for clean responses, or set `max_tokens` very high (e.g., 2000) so reasoning + answer both fit.

| Model ID | Size | Best for |
|----------|------|----------|
| `@cf/meta/llama-3.3-70b-instruct-fp8-fast` | 70B FP8 | Fast general chat (verified) |
| `@cf/moonshotai/kimi-k2.6` | — | General Kimi (verified) |
| `@cf/moonshotai/kimi-k2.7-code` | — | Kimi with tool calling (verified) |
| `@cf/qwen/qwen2.5-coder-32b-instruct` | 32B | Code generation |
| `@cf/deepseek/deepseek-r1-distill-qwen-32b` | 32B | Reasoning |

---

## 8. Common Gotchas

1. **Token ≠ Profile name**: The "jprofitxx" string in the user's setup was the token's friendly name, not the token. Always look for the literal string under "API Token" column, NOT the "Name" column.

2. **Account ID format confusion**: Cloudflare shows multiple identifiers in the dashboard — the `cfut_<uuid>` is for internal nav URLs, the 32-hex is for API calls. They're different. Use the 32-hex.

3. **Header format strictness**: `Authorization: Bearer <token>` is the ONLY valid header. Adding `"token=<token>"`, omitting `Bearer`, or prepending extra labels all fail with code 6111.

4. **Verify endpoint lies**: `/tokens/verify` returning success does NOT mean `/ai/run/*` will work. The verify endpoint checks header + token status; inference endpoints add IP allowlist enforcement. Always run the full verification sequence in Step 2 before declaring success.

5. **Free tier rate limits**: Cloudflare Workers AI free tier allows ~10,000 neurons/day. Heavy inference will burn through this fast. For high-volume usage, attach a paid Workers Paid plan ($5/mo minimum) for predictable pricing.

---

## 9. Recovery From "It Just Doesn't Work"

If after all the above inference still fails:

1. **Test from a different network** (mobile hotspot) — eliminates local IP block on your WiFi
2. **Test with a freshly-created token** — eliminates weird token state
3. **Test with a different account** if you have access — eliminates account-level restrictions
4. **Check Cloudflare status** at https://www.cloudflarestatus.com/ — Workers AI has occasional outages
5. **Verify the model exists** with `curl .../ai/models/search | jq '.result[].name'` — model catalogs change and old model IDs get deprecated
