# Adding New Hono Route Modules to an Existing Worker

## Pattern

Each route group lives in its own file under `functions/api/routes/`. New routes follow three steps:

### 1. Create the route module

```ts
// functions/api/routes/scanner.ts
import { Hono } from 'hono';
import type { Env } from '../../../src/types';

const scanner = new Hono<{ Bindings: Env }>();

scanner.get('/status', async (c) => {
  return c.json({ active: false, timestamp: Date.now() });
});

scanner.post('/start', async (c) => {
  return c.json({ success: true, active: true });
});

export default scanner;
```

### 2. Import and wire in route.ts

```ts
// functions/api/route.ts — add to imports
import scanner from './routes/scanner';

// Wire at root path
app.route('/scanner', scanner);

// And again at /api/* alias (frontend calls /api/scanner/*)
app.route('/api/scanner', scanner);
```

The `/api/*` alias is essential — the deployed Vite frontend calls `/api/scanner/status`, not `/scanner/status`.

### 3. Verify

```bash
curl https://example.com/api/scanner/status
curl https://example.com/scanner/status   # both should work
```

## D1 Usage in Routes

Routes that persist state to D1 should use the existing `d1MarketContextPut` / `d1MarketContextGet` helpers from `constants.tsx`:

```ts
import { d1MarketContextPut, d1MarketContextGet } from '../../../src/constants';

// Write
await d1MarketContextPut(env, 'scanner:state', { active: true }, 86400);

// Read
const state = await d1MarketContextGet(env, 'scanner:state');
```

**Pitfall**: D1 table schemas can diverge from what `d1MarketContextPut` INSERTs. Always check remote schema (see `references/d1-schema-mismatch.md`).

## Deploy

Push to `main` branch. Cloudflare Workers Builds *may* auto-deploy — but CI/CD can fail silently (build errors, missing secrets, dashboard misconfiguration). When in doubt, deploy manually:

```bash
npm install && npm run build && npx wrangler deploy
```

**Pitfall**: `wrangler deploy` fails with `assets.directory does not exist` if `dist/` is missing. Always run `npm run build` first.

## Adding Backend Data Endpoints

For routes that call D1, Alpaca APIs, or other services, follow the pattern in `bot.ts`:

```ts
bot.get('/daily-recap', async (c) => {
    try {
        const stmt = c.env.TRADE_DB.prepare('SELECT ... FROM table WHERE ...').bind(params);
        const { results } = await stmt.all();
        return c.json({ ok: true, data: results });
    } catch (err) {
        return c.json({ ok: false, error: errorMessage(err) }, 500);
    }
});
```

**Pitfall**: Always verify D1 column names against the actual schema (`PRAGMA table_info(table_name)`) before writing SELECT/INSERT. Repo code and deployed schema can diverge.
