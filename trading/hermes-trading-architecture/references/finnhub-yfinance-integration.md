# Finnhub + Yahoo Finance Live Data Integration

Integrated into Hermes Bridge (`hermes-bridge.py`) at `C:\Users\germi\OneDrive\Desktop\fib-station-main`.

## Finnhub

- **API Key**: `FINNHUB_API_KEY=REPLACE_WITH_FINNHUB_API_KEY` in `.env`
- **Endpoint**: `/api/hermes/finnhub/quote?symbol=VEEE`
- **Response**: `{"symbol":"VEEE","c":33.02,"h":46.61,"l":32.51,"o":37.485,"pc":38.51,"d":-5.49,"dp":-14.256}`
- **Fields**: `c`=current, `h`=high, `l`=low, `o`=open, `pc`=prev close, `d`=change, `dp`=change%
- **News**: `/api/hermes/finnhub/news?symbol=VEEE` (or `?symbol=general`)
- **Rate limit**: Free tier = 60 calls/min

## Yahoo Finance (yfinance)

- **Requires**: `pip install yfinance` (already installed in Hermes venv)
- **Endpoint**: `/api/hermes/yahoo/quote?symbol=VEEE`
- **Response**: `{"symbol":"VEEE","c":33.6,"h":46.6,"l":32.5,"pc":38.51,"d":-4.91,"dp":-12.75,"source":"yfinance"}`
- **No API key needed** — uses Yahoo's public finance API
- **Best for**: Fallback when Finnhub rate-limited; pre-market/after-hours data

## Data Freshness

| Source | Latency | Best For | Bad At |
|--------|---------|----------|--------|
| Finnhub | ~1-5s | Live quotes during market hours | Extended-hours, rate limits |
| Yahoo Finance | ~5-30s | Any-time fallback, pre-market | Speed during peak volume |
| Alpaca | ~15min+ | Positions, account, orders | Real-time prices (pre-market especially) |

## Common Issues

- **FINNHUB_API_KEY not configured**: Set the env var when starting the bridge process. The `.env` file has it, but `get_finnhub_quote()` uses `os.environ.get()` directly, not the fallback `_getenv()` — so it MUST be in the process environment.
- **Wrong symbol returned**: The Finnhub endpoint takes `?symbol=X` (singular). The server.ts proxy passes query params verbatim — if the UI sends `?symbols=X,Y` the bridge returns its default (AAPL).
- **yfinance not installed**: `pip install yfinance` in the Hermes venv. The yfinance function was added to hermes-bridge.py July 15, 2026.
- **Multiple quotes**: Finnhub only returns one symbol at a time. For batch quotes, call the endpoint in a loop or use the bridge's internal loop endpoint.