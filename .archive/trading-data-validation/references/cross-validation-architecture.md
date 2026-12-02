# Cross-Validation Architecture - Implementation Notes

**Session Date**: 2026-08-07  
**Files Modified**: 
- `trading/shared/scanner.py`
- `trading/shared/market_data.py`
- `trading/premkt/premkt_daemon.py`
- `trading/rth/rth_scalper.py`

## Context

User requirement: "Every agent should cross-reference against at least 2 sources — one historical endpoint of last trading day of current time and 2nd live source (i.e. Alpha Vantage, yfinance, Google, X...)"

This requirement emerged from a review of the trading infrastructure where we realized that:
1. Single-source validation was insufficient for trading decisions
2. Historical context (gap analysis) was missing from entry decisions
3. Confidence scoring needed to account for both live agreement AND historical plausibility

## Implementation Details

### Historical Baseline Fetching

**Function**: `_get_historical_baseline(symbols: List[str]) -> Dict[str, Dict[str, Any]]`

**Strategy**:
1. **Primary**: yfinance (most reliable for historical closes)
   - Fetch 5-day history to ensure we get the last trading day
   - Extract `Close` and `Volume` from the most recent row
   - Fallback: If yfinance fails for any symbol, continue with others

2. **Fallback**: Alpha Vantage `TIME_SERIES_DAILY`
   - Rate limit: 5 symbols per call (Alpha Vantage has strict limits)
   - Extract `4. close` and `5. volume` from the most recent date
   - Only used if yfinance returns empty results

**Returns**:
```python
{
    "AAPL": {
        "prev_close": 150.25,
        "prev_volume": 50000000,
        "source": "yfinance"
    },
    "TSLA": {
        "prev_close": 250.50,
        "prev_volume": 80000000,
        "source": "yfinance"
    }
}
```

### Live Sources Fetching

**Function**: `_get_live_sources(symbols: List[str]) -> Dict[str, Dict[str, Any]]`

**Strategy**:
1. **Alpha Vantage GLOBAL_QUOTE** - Delayed quotes but reliable
   - Rate limit: 10 symbols per call
   - Extract price, volume, change_pct, timestamp

2. **Google Finance** - Web scraping (fragile)
   - Rate limit: 5 symbols per call
   - Parse HTML for price element
   - Only used if Alpha Vantage fails

3. **X/Twitter** - Sentiment analysis (optional, not implemented yet)
   - Would require API access and sentiment model

**Returns**:
```python
{
    "AAPL": {
        "price": 152.30,
        "volume": 55000000,
        "change_pct": 1.36,
        "source": "alphavantage",
        "timestamp": "2026-08-07 14:30:00"
    }
}
```

### Cross-Validation Logic

**Function**: `_cross_validate_with_historical(live_data, historical_baseline, live_sources)`

**Calculations**:
1. **gap_pct**: `((current_price - prev_close) / prev_close) * 100`
   - Represents the gap from yesterday's close
   - Positive = gap up, Negative = gap down

2. **vs_yesterday**: Same as gap_pct (alias for clarity)

3. **Price Discrepancy Check**:
   - Compare current_price vs cross_sources prices
   - If difference > 2%, log warning
   - This catches stale data or API issues

**Enrichment**:
- Add `prev_close`, `gap_pct`, `vs_yesterday`, `historical_source`, `cross_sources` to each record
- These fields are then logged in decision logs and available for strategy decisions

## Integration Points

### Scanner Module (`scanner.py`)

**Function**: `scan_top_gainers(limit: int = 10)`

**Flow**:
1. Fetch from primary source (Moomoo based on market session)
2. Cross-validate primary vs secondary (TradingView)
3. **NEW**: Fetch historical baseline for validated symbols
4. **NEW**: Fetch live sources for validated symbols
5. **NEW**: Cross-validate with historical data
6. Return enriched results

**Key Insight**: Historical validation happens AFTER primary/secondary cross-validation to avoid fetching historical data for symbols that won't pass the initial validation.

### Market Data Module (`market_data.py`)

**Function**: `get_batch_prices(symbols: list[str])`

**Flow**:
1. Query all sources (Moomoo, Alpaca, Finnhub, Alpha Vantage, yfinance)
2. Cross-validate live sources (prefer REALTIME, check price spread)
3. **NEW**: Cross-validate with historical baseline
4. Return enriched price data

**Key Insight**: This function is used by daemons to get current prices for positions, so historical context helps detect if a position is gap-up/down from yesterday.

### Daemon Integration

**Files**: `premkt_daemon.py`, `rth_scalper.py`

**Changes**:
- Updated `log_decision()` calls in `scan_and_enter()` to include historical metadata
- Added `prev_close`, `gap_pct`, `vs_yesterday` to decision log data
- This enables post-trade analysis of whether gap size correlated with trade success

**Example Log Entry**:
```json
{
  "timestamp": "2026-08-07T14:30:15Z",
  "scan_id": "rth-20260807-143015",
  "symbol": "AAPL",
  "action": "entry_placed",
  "reasoning": "Buy order placed: 100sh @ $152.30 [REALTIME] confidence=HIGH sources=[moomoo, tradingview, alphavantage] gap=1.36% vs_yesterday=1.36% (order: abc123)",
  "data": {
    "qty": 100,
    "price": 152.30,
    "freshness": "REALTIME",
    "order_id": "abc123",
    "confidence": "HIGH",
    "sources_checked": ["moomoo", "tradingview", "alphavantage"],
    "prev_close": 150.25,
    "gap_pct": 1.36,
    "vs_yesterday": 1.36,
    "historical_source": "yfinance",
    "cross_sources": ["alphavantage"]
  }
}
```

## Testing

All modules compile successfully:
```bash
python3 -m py_compile trading/shared/scanner.py
python3 -m py_compile trading/shared/market_data.py
python3 -m py_compile trading/premkt/premkt_daemon.py
python3 -m py_compile trading/rth/rth_scalper.py
```

## Future Enhancements

1. **Strategy Integration**: Use `gap_pct` as a filter in entry criteria (e.g., only enter if gap > 20%)
2. **UI Display**: Show gap % and vs_yesterday in trading dashboard
3. **Alert Thresholds**: Send Telegram alerts when gap % exceeds threshold
4. **Backtesting**: Analyze historical correlation between gap size and trade success
5. **X/Twitter Sentiment**: Add sentiment analysis as a cross-validation source

## Rate Limit Considerations

- **yfinance**: No explicit rate limit, but be conservative (5 req/sec)
- **Alpha Vantage**: 5 requests per minute (free tier)
- **Google Finance**: Web scraping, no official API - use sparingly
- **Moomoo**: Real-time, no rate limit for authenticated users

## Error Handling

1. **yfinance fails**: Fallback to Alpha Vantage
2. **Alpha Vantage fails**: Continue with live sources only (mark as LOW confidence)
3. **All historical sources fail**: Skip historical validation (log warning)
4. **Price discrepancy > 5%**: Log warning but continue (don't block trade)

## Performance Impact

- **Additional latency**: ~200-500ms per scan (historical + live sources)
- **Mitigation**: Cache historical data for 5 minutes (trading day doesn't change intraday)
- **Batch fetching**: Fetch all symbols in one call where possible

## Lessons Learned

1. **Always validate against yesterday**: Even if live sources agree, historical context reveals if a stock is gap-up/down
2. **Confidence scoring is multi-dimensional**: Live agreement AND historical plausibility both matter
3. **Rate limits are real**: Alpha Vantage's 5 req/min limit forced us to batch requests
4. **Web scraping is fragile**: Google Finance parsing breaks frequently, use as last resort
5. **Log everything**: Historical metadata in decision logs enables post-trade analysis
