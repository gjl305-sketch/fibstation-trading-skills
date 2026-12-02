# Fib Station Proxy Debug — 2026-07-16

## Problem
UI loads but shows $0.00 for all ticker tape prices, KPIs, positions, charts.

## Root Cause
`server.ts` only defines explicit proxy routes for `/api/hermes/health` and `/api/hermes/settings`. All other `/api/hermes/*` requests fall through to Vite SPA middleware (or production static + wildcard `app.get("*")`), which returns `index.html` instead of JSON.

The frontend `loadQuotes()` function calls `fetch('/api/hermes/quotes?symbols=BTC,ETH,...')` — gets back HTML, `JSON.parse()` fails silently, state stays at initial zeros.

## Symptoms
- `curl http://localhost:5000/api/hermes/health` → JSON (proxied correctly)
- `curl http://localhost:5000/api/hermes/quotes?symbols=BTC` → HTML (SPA fallback)
- Browser snapshot shows "BTC/USD $0.00 +0.00%" for all symbols
- Bridge on port 8081 serves correct data: `curl http://localhost:8081/api/hermes/quotes?symbols=BTC` → `{"quotes":{"BTC":{...}}}`

## Fix
Add catch-all proxy in `server.ts` before Vite middleware:

```typescript
app.all("/api/hermes/*", async (req, res) => {
  const bridgePath = req.url;
  const method = req.method;
  const options = { method };
  if (["POST", "PUT", "PATCH"].includes(method) && req.body !== undefined) {
    options.body = req.body;
  }
  const proxied = await proxyHermes(bridgePath, options);
  res.status(proxied.ok ? 200 : proxied.status).json(proxied.data);
});
```

## Verification
```bash
curl -s http://localhost:5000/api/hermes/quotes?symbols=BTC,ETH,SOL
# Should return: {"quotes":{"SOL":{...},"ETH":{...},"BTC":{...}}, "timestamp":"..."}
curl -s http://localhost:5000/api/hermes/positions
# Should return: [{"symbol":"CRNX","qty":-1000,...},...]
curl -s http://localhost:5000/api/hermes/account
# Should return: {"equity":87289.17,"cash":170756.19,...}
```

## Frontend Architecture Note
The tape is populated from `s.screener` state, which is initialized with zeros:
```javascript
screener: WATCHLIST.map(a => ({ asset: a, price: 0, change: 0, rsi: 50, ... }))
```
Then `loadQuotes()` fetches from `/api/hermes/quotes?symbols=WATCHLIST+HEAT_SYMS` and updates with real prices. The WATCHLIST itself is hardcoded — this is a separate known debt item (see "NO HARDCODED SYMBOLS" pitfall).
