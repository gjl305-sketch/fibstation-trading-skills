# TradingView Screener Widget — Data Extraction

## Widget HTML (Top Gainers)
```html
<div class="tradingview-widget-container">
  <div class="tradingview-widget-container__widget"></div>
  <div class="tradingview-widget-copyright">
    <a href="https://www.tradingview.com/screener/" rel="noopener nofollow" target="_blank">
      <span class="blue-text">Stock Screener</span>
    </a>
    <span class="trademark"> by TradingView</span>
  </div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-screener.js" async>
  {
    "market": "america",
    "showToolbar": true,
    "defaultColumn": "performance",
    "defaultScreen": "top_gainers",
    "isTransparent": false,
    "locale": "en",
    "colorTheme": "dark",
    "width": "100%",
    "height": 550
  }
  </script>
</div>
```

## React Component Version
```jsx
// TradingViewWidget.jsx
import React, { useEffect, useRef, memo } from 'react';

function TradingViewWidget() {
  const container = useRef();

  useEffect(() => {
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-screener.js";
    script.type = "text/javascript";
    script.async = true;
    script.innerHTML = `{
      "market": "america",
      "showToolbar": true,
      "defaultColumn": "performance",
      "defaultScreen": "top_gainers",
      "isTransparent": false,
      "locale": "en",
      "colorTheme": "dark",
      "width": "100%",
      "height": 550
    }`;
    container.current.appendChild(script);
  }, []);

  return (
    <div className="tradingview-widget-container" ref={container}>
      <div className="tradingview-widget-container__widget"></div>
    </div>
  );
}

export default memo(TradingViewWidget);
```

## Data Extraction Approaches

### Browser Snapshot (works in headless)
The accessibility tree captures all table data. Navigate to `tradingview.com/screener/`, use `browser_snapshot(full=true)` to get the full table. Columns: Symbol, Price, Chg%, Vol, Rel Vol, Mkt Cap, P/E, EPS, etc.

**Limitation**: JS console returns null in headless browser — cannot programmatically sort or filter.

### API (programmatic, preferred)
```python
# TradingView screener API — same data as the widget
TV_SCANNER_URL = "https://scanner.tradingview.com/america/scan"
payload = {
    "symbols": {"tickers": [], "query": {"types": ["stock"]}},
    "columns": ["name","description","close","change","change_abs","volume",
                 "market_cap_basic","average_volume_10d_calc"],
    "sort": {"sortBy": "change", "sortOrder": "desc"},
    "range": [0, 50],
    "filter": [
        {"left":"close","operation":"greater","right":0.20},
        {"left":"close","operation":"less","right":100},
        {"left":"volume","operation":"greater","right":50000},
        {"left":"type","operation":"equal","right":"stock"},
        {"left":"exchange","operation":"in_range","right":["AMEX","NASDAQ","NYSE"]}
    ]
}
```

**Limitation**: Returns current market data only, NOT historical per-day data.

### Headless Serving (for widget rendering)
```bash
# Serve from home directory
python3 -m http.server 8768 --directory ~
# Navigate to: http://127.0.0.1:8768/tv-screener-gainers.html
```
**Pitfall**: `file://` protocol returns empty snapshots — must use HTTP server.

## defaultScreen Options
- `top_gainers` — biggest % gainers (what we use for momentum)
- `top_losers` — biggest % losers
- `most_active` — highest volume
- `new_high` — 52-week highs
- `new_low` — 52-week lows
- `unusual_volume` — unusual volume activity
