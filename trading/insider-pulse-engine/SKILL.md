---
name: insider-pulse-engine
description: 'Fibbs Capital Edge Insider Pulse — backend data engine for insider clusters, congressional trades, market legends, movers, and news with fire ratings.'
---

# Insider Pulse Engine

Backend data engine for the **Fibbs Capital Edge Insider Pulse** — the ultimate market intelligence layer.

## Overview

Collects, caches, and serves:
- **Insider Cluster Buys** — OpenInsider.com / SEC Form 4 cluster detection
- **Congressional Trades** — CapitolTrades, House Clerk, Pelosi spotlight
- **Market Legends** — Buffett, Jones, Dalio, Wood, Griffin profiles + 13F holdings
- **Top Market Movers** — Tradier API, Yahoo Finance, TradingView
- **High-Conviction News** — Fire rating system (1-3🔥) based on confluence scoring
- **Media Channels** — Fox Business show schedule, YouTube trading channels

## Architecture

```
Local Hermes Cron Jobs → Python Collectors → File Cache → API Server → Dashboard
```

- Cron job runs every 30 minutes to refresh data
- Cache TTL: insiders 4h, congress 6h, movers 15min
- API server on port 8769
- All endpoints available at http://localhost:8769/api/pulse/

## Files

- `scripts/insider_pulse_engine.py` — Main engine (585 lines)
- Cache: `cache/insider_pulse/*.json`

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/pulse` | Full pulse dataset |
| `GET /api/pulse/insiders` | Insider cluster buys |
| `GET /api/pulse/congress` | Congressional trades |
| `GET /api/pulse/legends` | Market legend profiles |
| `GET /api/pulse/movers` | Top performers |
| `GET /api/pulse/news` | News with fire ratings |
| `GET /api/pulse/media` | Fox/Youtube media |
| `GET /health` | Health check |

## Fire Rating System

- **1🔥** Standard interest — single source signal
- **2🔥🔥** High — aligns with volume or single insider/Congress move
- **3🔥🔥🔥** Very hot — strong multi-source confluence (news + cluster + congressional + your technicals)

Automatic boost when confluence exists with chart indicators or recent filings.

## Data Sources

- OpenInsider.com — Cluster insider buys
- SEC EDGAR Forms 3/4/5 — Executive transactions
- CapitolTrades.com — Congressional disclosures
- Tradier API — Live quotes and market data
- Yahoo Finance — Market movers (fallback)
- SEC 13F — Hedge fund holdings (legends)

## Usage

```bash
# Collect all data
python scripts/insider_pulse_engine.py --action collect-all

# Start API server
python scripts/insider_pulse_engine.py --action serve --port 8769

# Collect specific sections
python scripts/insider_pulse_engine.py --action collect-insiders
python scripts/insider_pulse_engine.py --action collect-congress
python scripts/insider_pulse_engine.py --action collect-movers
python scripts/insider_pulse_engine.py --action collect-news

# Output as JSON
python scripts/insider_pulse_engine.py --action collect-all --json
```

## Cron Job

A `no_agent` cron job refreshes all data every 30 minutes:
- Script: `insider_pulse_engine.py --action collect-all`
- Schedule: `every 30m`
- No LLM required — pure data refresh

## Caching

All data cached in `cache/insider_pulse/` with timestamps:
- `insider_clusters.json` — 4h TTL
- `congress_trades.json` — 6h TTL
- `market_movers.json` — 15min TTL
- Fresh data on every cron tick

## Frontend Integration

The API server automatically enables CORS for dashboard integration. The existing dashboard can fetch data from `http://localhost:8769/api/pulse/` without any CORS configuration.


## Canonical Risk Parameters (2026-07-25)

> **Strategy revision (2026-07-25):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop, 30% hard profit target, ratchets for profit taking only.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView screener) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% fixed (never changes)** | Replaces ATR-based stops |
| Hard profit target | **30%** | Sell full position if hit |
| Ratchet (profit taking ONLY) | +8% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +15% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +23% → partial | Does NOT move the stop |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |