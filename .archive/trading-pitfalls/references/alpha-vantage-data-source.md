# Alpha Vantage Data Source (Added 2026-07-30)

## API Key
```
4AAM08UA32BRWL8H
```
Stored in `.env` as `ALPHA_VANTAGE_API_KEY`.

## REST Endpoint
```
https://www.alphavantage.co/query?function=TOP_GAINERS_LOSERS&apikey=4AAM08UA32BRWL8H
```

## Available Functions
- `TOP_GAINERS_LOSERS` — Top gainers, losers, and most active US tickers (free)
- `TIME_SERIES_INTRADAY` — Intraday OHLCV data (symbol, interval)
- `SECTOR_PERFORMANCE` — Daily sector performance

## MCP Server
The Alpha Vantage MCP server at `https://mcp.alphavantage.co/mcp` provides 50+ tools via the MCP protocol. Configured in Hermes config.yaml with header auth:
```yaml
mcp:
  servers:
    alphavantage:
      url: "https://mcp.alphavantage.co/mcp"
      auth:
        type: header
        header: "X-API-Key: 4AAM08UA32BRWL8H"
      enabled: true
```

## Usage for Scanner Verification
Cross-verify TradingView scanner results against Alpha Vantage's top gainers:
```python
curl -s "https://www.alphavantage.co/query?function=TOP_GAINERS_LOSERS&apikey=4AAM08UA32BRWL8H"
```
Compare symbol, price, change %, and volume. Discrepancies indicate stale data.

## Rate Limits
- 5 API calls per minute (free tier)
- 500 API calls per day (free tier)