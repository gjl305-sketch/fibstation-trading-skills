# Data Freshness Verification & Fib Station Architecture

## The Problem

Dashboard data (Alpaca snapshots via fibo_dashboard_server.py on port 8767) looks current but is actually stale. Alpaca's free tier returns delayed/previous-close data during pre-market and can lag during market hours.

## The Fix — Always Verify with a Live Source

When a user reports "data is still stale" or you're presenting market data:

1. **Cross-reference with yfinance** (available in Hermes venv):
   ```python
   import yfinance as yf
   ticker = yf.Ticker("VEEE")
   info = ticker.info
   price = info.get('currentPrice', info.get('regularMarketPrice', 'N/A'))
   change = info.get('regularMarketChangePercent', 'N/A')
   ```

2. **Compare bridge data vs live source** — if they differ by more than a few seconds of latency, the data is stale.

3. **Never trust Alpaca snapshots as live data** — Alpaca's free tier snapshots (`/v2/stocks/snapshots`) return previous-close data during pre-market and can lag significantly during market hours.

## The Canonical Data Stack: Fib Station

The real data infrastructure lives at:
```
C:\Users\germi\OneDrive\Desktop\fib-station-main
```

| Layer | Port | Purpose |
|-------|------|---------|
| **Hermes Bridge** | 8081 | Python server, serves live Alpaca/Moomoo/Tradier data via urllib |
| **Fib Station** | 5000 | Express + Vite server, proxies to bridge, serves React UI |
| **yfinance** | — | Live market data fallback/verification (direct from Yahoo) |

**Stack**: `hermes-bridge.py` (port 8081) → `server.ts` (port 5000) → Browser UI

### Starting the Stack

```bash
# 1. Hermes Bridge (Python)
cd "C:/Users/germi/OneDrive/Desktop/fib-station-main"
HERMES_ROOT="C:/Users/germi/AppData/Local/hermes" BRIDGE_PORT=8081 python hermes-bridge.py --port 8081

# 2. Fib Station (Express + Vite)
cd "C:/Users/germi/OneDrive/Desktop/fib-station-main"
HERMES_BRIDGE_URL=http://127.0.0.1:8081 PORT=5000 npx tsx server.ts

# 3. Verify health
curl http://127.0.0.1:5000/api/health
curl http://127.0.0.1:5000/api/hermes/health
```

### Key Files

| File | Purpose |
|------|---------|
| `hermes-bridge.py` | Canonical bridge — serves data endpoints (port 8081) |
| `hermes_bridge.py` | Thin wrapper re-exporting `hermes-bridge.py` |
| `hermes_bridge_ext.py` | Extension endpoints (quotes, movers, world indices, news) |
| `server.ts` | Express server with Vite, proxies to bridge (port 5000 via env PORT) |
| `bridge/` | Package with adapters: `topology.py`, `execution.py`, `tradier.py`, `conversations.py`, `alpaca_protection.py`, `market_intelligence.py` |
| `Dockerfile` | Container for Fib Station (port 3000) |
| `Dockerfile.bridge` | Container for Hermes Bridge (port 8081) |

### What NOT to Use

- **fibo_dashboard_server.py** (port 8767) — separate stale Python dashboard using Alpaca snapshot data. Different from the real Fib Station.
- **dashboard-server.py / dashboard-server-v3.py / dashboard-server-v4.py** — legacy dashboards, not the canonical data source.

## Infrastructure Discovery Protocol

Before deploying ANY new service or dashboard:

1. **Check for existing project directories**: `ls "C:/Users/germi/OneDrive/Desktop/" | grep -i fib`
2. **Check the fib-station-main project**: It's the canonical data source with Hermes Bridge + Fib Station
3. **Check port availability**: `netstat -ano | grep ":PORT"` — if SYN_SENT connections exist, something is trying to reach that port
4. **Check .env.example**: Tells you the expected architecture (bridge URL, app URL, ports)
5. **Check package.json scripts**: Tells you how to start the server (`npm run dev` = `tsx server.ts`)

## Data Freshness Verification Checklist

When a user says "data is still stale":

1. [ ] Compare dashboard data with yfinance live data
2. [ ] Check if the dashboard is using Alpaca snapshots (likely stale)
3. [ ] Check if the Fib Station stack is running (bridge 8081 + server 5000)
4. [ ] If using the fibo_dashboard_server.py (port 8767), kill it and use the real Fib Station
5. [ ] Verify the Hermes Bridge is proxying to the correct data sources
6. [ ] If Finnhub is configured, use it as an alternative live source