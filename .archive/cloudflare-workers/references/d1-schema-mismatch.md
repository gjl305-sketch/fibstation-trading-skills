# D1 Schema Mismatch Debugging

## Problem

`INSERT OR REPLACE INTO market_context (id, data, expires_at) VALUES (?, ?, ?)` fails with:

```
D1_ERROR: NOT NULL constraint failed: market_context.context_key: SQLITE_CONSTRAINT
```

The D1 table has more columns with `NOT NULL` constraints than the INSERT supplies.

## Root Cause

The `CREATE TABLE` has additional NOT NULL columns that the INSERT doesn't provide:

```sql
CREATE TABLE market_context (
  id          TEXT PRIMARY KEY,
  context_key TEXT NOT NULL,      -- ← MISSING from INSERT
  data        TEXT NOT NULL,
  created_at  INTEGER NOT NULL,   -- ← MISSING from INSERT
  expires_at  INTEGER NOT NULL
);
```

## Fix

### Step 1: Update the INSERT

Add the missing columns and values:

```ts
const now = Date.now();
const id = `${key}:${now}`;  // unique composite key

await env.DB.prepare(
  'INSERT OR REPLACE INTO market_context (id, context_key, data, created_at, expires_at) VALUES (?, ?, ?, ?, ?)',
)
  .bind(id, key, JSON.stringify(value), now, now + ttlSeconds * 1000)
  .run();
```

### Step 2: Update the SELECT

Since `id` is now `key:timestamp` (not just `key`), query by `context_key` instead:

```ts
const res = await env.DB.prepare(
  'SELECT data FROM market_context WHERE context_key = ? AND expires_at > ? ORDER BY created_at DESC LIMIT 1',
)
  .bind(key, Date.now())
  .first<string>('data');
```

## Prevention

Always check the actual deployed D1 schema before writing INSERT statements, especially in existing codebases:

```bash
npx wrangler d1 execute <db-name> --remote --command "PRAGMA table_info(market_context)"
```

This reveals all columns, types, NOT NULL constraints, and defaults. The repo code AND the deployed worker may diverge — always trust the remote schema.