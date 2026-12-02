# API Response Shape Mismatch — Debugging Recipe

## The Signal

A frontend component that makes a fetch/axios call crashes with:

```
Cannot read properties of undefined (reading 'cash')
Cannot read properties of undefined (reading 'equity')
TypeError: data.account is undefined
```

**This is NOT a null-check bug.** It is a data-contract violation: the frontend's type definition for the API response does not match what the backend actually returns.

## Reproduction (from hermes-trading fix, 2026-06-05)

### Setup
- Frontend: React + Vite + TypeScript (Cloudflare Workers static assets)
- Backend: Hono on Cloudflare Workers, D1 database
- API: Alpaca brokerage API

### The Code That Broke

**Frontend** (`PositionsList.tsx`) defined its own response interface:

```ts
interface AlpacaPortfolioResponse {
  account: {
    equity: string;
    cash: string;
    buying_power: string;
    portfolio_value: string;
  };
  positions: Array<{ symbol: string; qty: string; ... }>;
}

// Then accessed:
const { data } = await api.get<AlpacaPortfolioResponse>('/api/brokers/alpaca/portfolio');
cash: parseFloat(data.account.cash) || 0,  // CRASH: data.account is undefined
```

**Backend** (`brokers.ts` route) called `service.getPortfolio()` and returned the result directly:

```ts
const portfolio = await service.getPortfolio();
return c.json(portfolio);  // Returns Portfolio object directly
```

**Backend** (`alpaca.ts`) returned `Portfolio` type:

```ts
return {
  broker: 'alpaca',
  cash: Number(account.cash),       // Not under .account
  equity: Number(account.equity),
  buyingPower: Number(account.buying_power),
  positions: mappedPositions,        // Already in shared Position format
  orders: mappedOrders,
};
```

### The Fix

Stop re-parsing. The backend already returns `Portfolio` — use it directly:

```ts
const { data } = await api.get<Portfolio>('/api/brokers/alpaca/portfolio');
setPortfolio('alpaca', data);
```

Remove the `AlpacaPortfolioResponse` interface entirely — it was a stale mirror.

## Detection Pattern

When debugging `Cannot read properties of undefined (reading 'X')`:

1. Look at the **dot chain** in the error: `data.account.cash` → `account` is undefined
2. The defined-but-undefined property (`account`) is the frontend's assumed nesting layer that doesn't exist in the response
3. The actual property being read (`cash`) probably does exist — just at a different path
4. Run `curl <endpoint>` to see the real shape
5. Compare against the frontend interface definition

## Prevention

- Do not define local response interfaces that mirror the backend — use shared types
- When the backend is in the same monorepo, import the shared `Portfolio` type instead of reinventing it
- If you must define a local interface, verify it against a live `curl` response
- After refactoring backend return shapes, grep the frontend for any stale response interfaces
