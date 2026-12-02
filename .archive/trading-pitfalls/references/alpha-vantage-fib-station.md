# Alpha Vantage in Fib Station

## Integration Pattern
Wired as an in-process REST route inside `windows_fib_station_server.py`, not as a separate MCP server.

## Routes Added
- `GET /api/hermes/alphavantage?function=FUNCTION&symbol=SYMBOL` — generic query
- `GET /api/hermes/alphavantage/verify` — cross-checks scanner vs AV

## Bridge Function
In `hermes-bridge.py`:
```python
def alphavantage_query(function: str, symbol: str | None = None) -> dict:
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY", "4AAM08UA32BRWL8H")
    url = f"https://www.alphavantage.co/query?function={function}&apikey={api_key}"
    if symbol:
        url += f"&symbol={symbol}"
    # ...urllib.request ...
```

## Key Functions Used
- `TOP_GAINERS_LOSERS` — top gainers/losers/most active
- `TIME_SERIES_INTRADAY` — intraday bars (1min/5min/15min/30min/60min)
- `SECTOR` — sector performance

## Verification
```
curl http://127.0.0.1:5000/api/hermes/alphavantage
```
Returns 20 gainers with ticker, price, change %, volume.