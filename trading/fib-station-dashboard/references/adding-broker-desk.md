# Adding a New Broker Desk Card to Fib Station

Reference pattern for integrating a standalone trading desk into Fib Station.

## Step 1: Create the desk HTML

Copy from `moomoo-desk.html` as template. Key differences per broker:

- **Title**: Change `<h1>` and `<title>` to match broker name
- **Color**: Change accent color (e.g., `--purple` for Alpaca)
- **Data sources**: Use `/api/hermes/{broker}/*` endpoints NOT direct broker API calls
- **Harness URL**: Update to match the deployed CF Worker for this broker

## Step 2: Register in Fib Station Server

File: `scripts/windows_fib_station_server.py`, line ~142

```python
_PUBLIC_ROOT_FILES = frozenset({
    "index.html", "support.js", "image-slot.js", "favicon.ico",
    "moomoo-desk.html",  # existing
    "alpaca-desk.html",  # add new desk
})
```

## Step 3: Add nav button in index.html

In the agent card tabs section (~line 3774), mirror existing desk button patterns.
Open desk in a new tab or popup window.

Example:
```javascript
<button onClick="window.open('/alpaca-desk.html', 'Alpaca Desk', 'width=1200,height=800')">
  ALPACA
</button>
```

## Step 4: Verify

Open `http://127.0.0.1:5000/alpaca-desk.html` and check:
- Account data loads from `/api/hermes/account`
- Positions load from `/api/hermes/positions`
- Harness connects to deployed CF Worker
- Trade history loads from `/api/hermes/trades?broker=alpaca`

## Desk pattern requirements (mandatory)

1. **CSS variables** — must use Fib Station shared design system
2. **Data sources** — must use `/api/hermes/*` endpoints, NOT direct broker API calls
3. **Connection failures** — show "Loading..." or cached data, never blank page
4. **Trading rules** — harness chat must respect 10% trail, 30% target limits
5. **Auto-refresh** — every 10-15 seconds minimum
6. **Session indicator** — PRE-MARKET, REGULAR, EXTENDED, CLOSED (Central Time)
7. **Back link** — always include return link to main desk

## Pitfalls

- **Not registering in _PUBLIC_ROOT_FILES** — desk file won't be served by Fib Station server, 404 instead
- **Direct broker API calls** — desks should use `/api/hermes/*` for consistency and authentication; direct calls bypass auth
- **Duplicate server processes** — after editing server.py, delete __pycache__ and use `python -B` to avoid stale bytecode
- **Hardcoded tickers** — never hardcode tickers in desk JS; fetch them dynamically from scanner data
