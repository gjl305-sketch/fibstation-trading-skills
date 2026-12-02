# Think harness — per-desk model routing (bring-your-own provider)

The desk decision agents (@cloudflare/think) pick the inference model via
getModel(). Three return shapes, three routes:

- string @cf/... → Workers AI via the AI binding
- string provider/model slug (e.g. openrouter/deepseek/deepseek-v4-flash) → CF AI Gateway (needs gateway config)
- full LanguageModel (createOpenAI(...)(slug)) → bring-your-own provider directly; no gateway setup, no extra package beyond @ai-sdk/openai (already ships with think)

Per-desk env-switch pattern (each desk has isolated wrangler vars + secrets):

```ts
import { Think, type ThinkModel } from "@cloudflare/think";
import { createOpenAI } from "@ai-sdk/openai";

getModel(): ThinkModel {
  if (this.env.LLM_PROVIDER === "openrouter") {
    return createOpenAI({
      apiKey: this.env.OPENROUTER_API_KEY ?? "",
      baseURL: "https://openrouter.ai/api/v1",
    })(this.env.THINK_MODEL || "deepseek/deepseek-v4-flash");
  }
  return this.env.THINK_MODEL || "@cf/zai-org/glm-4.7-flash";
}
```

wrangler.jsonc: put THINK_MODEL in vars (plain config), set LLM_PROVIDER=
"openrouter" only on the desk leaving CF, and store OPENROUTER_API_KEY as a
secret (wrangler secret put), never in vars. ThinkModel is exported from
@cloudflare/think — annotate getModel's return type or the LanguageModel branch
fails typecheck.

Deploy/secrets discipline:
- A stale CLOUDFLARE_API_TOKEN in the shell env breaks every wrangler call
  (Invalid access token 9109) — run env -u CLOUDFLARE_API_TOKEN wrangler ... to
  fall back to OAuth.
- echo $KEY | env -u CLOUDFLARE_API_TOKEN wrangler secret put NAME --name worker-name
- npm run typecheck before deploy catches getModel signature errors.
- A backgrounded multi-desk deploy loop can exit before the last desk — verify
  each worker separately with wrangler deployments list.

Free-model reality check: z-ai/glm-5.3-flash on OpenRouter is PAID (no :free
variant; the stealth/ox-alpha free listing is dead). Workers AI flash tiers
(@cf/zai-org/glm-5.3-flash) are cheap but may need a paid plan;
@cf/zai-org/glm-4.7-flash stays the free default. Confirm live availability
before wiring a THINK_MODEL you expect to be free.
