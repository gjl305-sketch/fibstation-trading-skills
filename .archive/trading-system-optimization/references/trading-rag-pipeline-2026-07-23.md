# Trading RAG Pipeline (2026-07-23)

## Architecture
Searchable trade history using TF-IDF local index. No external dependencies beyond stdlib.

### Components
| File | Purpose |
|------|---------|
| `trading-rag-ingest.py` | Builds search index from trade data, provides `--ingest`, `--search`, `--stats` |
| `rag_index.json` | Serialized index (auto-built on first search) |
| `trading-event-daemon.py` | Serves `/rag/search?q=query` and `/rag/stats` endpoints on port 5002 |

### Data Sources Ingested
1. `trade_outcomes.json` — Alpaca trade history
2. `trading_events.jsonl` — Real-time events from daemon (fills, cancels, account changes)
3. `scanner_log.json` — Scanner attribution (which scanner found which symbol)
4. `decision_log.jsonl` — Full decision trail (scan, enter, exit, skip with reasoning)
5. `ruthless_scalper_state.json` — Moomoo tracked positions and daily stats
6. `moomoo_scalper_state.json` — Moomoo scalper state

### Search API
```
GET /rag/search?q=<query>&limit=10
GET /rag/stats
GET /prices              (proxies to yfinance feed on port 5003)
```

### Query Examples
- `?q=DFNS` — find all events/decisions about DFNS
- `?q=fill order` — find all fill events
- `?q=Moomoo position` — find Moomoo position data
- `?q=scanner` — find all scanner attributions

### Rebuild Index
```bash
python trading-rag-ingest.py --ingest
```
Run after new trades are recorded. The daemon auto-rebuilds on first search if index is missing.

### TF-IDF Scoring
- Tokenizes text into lowercase words
- Computes TF-IDF score for each document against query
- Boosts exact phrase matches (2x) and symbol matches (1.5x)
- Boosts recent events (within 24h: 1.2x)
- Returns top-N ranked results
