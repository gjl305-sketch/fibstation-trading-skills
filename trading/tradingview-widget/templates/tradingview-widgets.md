# TradingView Widget Code Snippets

Battle-tested embed snippets, ready to drop into HTML or React. All three were used in the live system on 2026-06-06 against the real heatmap, vision scanner, and market data.

## 1. Crypto Heatmap (treemap, color-coded by % change)

`blockSize` controls what determines cell area; `blockColor` controls the color dimension.

| `blockSize` | Meaning |
|---|---|
| `24h_vol_cmc` | 24h volume in USD (default - best for momentum hunting) |
| `market_cap_calc` | Market cap |
| `change\|60` / `change\|240` / `change\|1D` | 1h / 4h / 24h % change as area |

| `blockColor` | Meaning |
|---|---|
| `change\|60` | Color by 1h % change |
| `change\|240` | Color by 4h % change |
| `change\|1D` | Color by 24h % change |

The vision model CAN read the major (large) cells on a 1080p screenshot but struggles with the smaller ones. The heatmap is best for visual sector-rotation scans by a human, not for programmatic data extraction.

```html
<div class="tradingview-widget-container" style="width:100%;height:100%">
  <div class="tradingview-widget-container__widget" style="width:100%;height:calc(100% - 32px)"></div>
  <div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/heatmap/crypto/" rel="noopener nofollow" target="_blank"><span class="blue-text">Crypto Heatmap</span></a><span class="trademark"> by TradingView</span></div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-crypto-coins-heatmap.js" async>
  {
  "dataSource": "Crypto",
  "blockSize": "24h_vol_cmc",
  "blockColor": "change|240",
  "locale": "en",
  "symbolUrl": "",
  "colorTheme": "dark",
  "hasTopBar": true,
  "isDataSetEnabled": true,
  "isZoomEnabled": true,
  "hasSymbolTooltip": true,
  "isMonoSize": false,
  "width": "100%",
  "height": "100%"
}
  </script>
</div>
```

## 2. Vision Scanner (advanced chart with MACD + RSI + Volume)

This is the page the AI opens in a browser to read MACD/RSI values from the chart legend. Studies array defines the indicators rendered.

Available study IDs (URL-encoded `;`):
- `STD;MACD` - MACD line, signal, histogram
- `STD;RSI` - RSI(14)
- `STD;Relative%1Volume%1at%1Price` - Volume profile
- `STD;Bollinger%Bands` - Bollinger
- `STD;Stochastic%RSI` - Stochastic RSI
- `STD;EMA` / `STD;SMA` - moving averages
- `STD;ATR` - average true range
- `STD;OBV` - on-balance volume
- `STD;Ichimoku%Cloud` - Ichimoku

```html
<div class="tradingview-widget-container" style="height:100%;width:100%">
  <div class="tradingview-widget-container__widget" style="height:calc(100% - 32px);width:100%"></div>
  <div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/symbols/NASDAQ-QQQ/" rel="noopener nofollow" target="_blank"><span class="blue-text">QQQ chart</span></a><span class="trademark"> by TradingView</span></div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js" async>
  {
  "allow_symbol_change": true,
  "calendar": false,
  "details": true,
  "hide_side_toolbar": false,
  "hide_top_toolbar": false,
  "hide_legend": false,
  "hide_volume": false,
  "hotlist": true,
  "interval": "5",
  "locale": "en",
  "save_image": true,
  "style": "1",
  "symbol": "NASDAQ:QQQ",
  "theme": "dark",
  "timezone": "America/Chicago",
  "backgroundColor": "#0F0F0F",
  "gridColor": "rgba(242, 242, 242, 0.06)",
  "watchlist": [],
  "withdateranges": true,
  "compareSymbols": [
    { "symbol": "BITSTAMP:BTCUSD", "position": "SameScale" }
  ],
  "studies": [
    "STD;MACD",
    "STD;RSI",
    "STD;Relative%1Volume%1at%1Price"
  ],
  "autosize": true
}
  </script>
</div>
```

## 3. Market Hotlist (gainers / active / losers)

Right-panel widget for live screener-style data. Tab choices are `Active` (volume leaders), `Gainers`, `Losers`.

```html
<div class="tradingview-widget-container">
  <div class="tradingview-widget-container__widget"></div>
  <div class="tradingview-widget-copyright"><a href="https://www.tradingview.com/markets/stocks-usa/" rel="noopener nofollow" target="_blank"><span class="blue-text">Stocks today</span></a><span class="trademark"> by TradingView</span></div>
  <script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-hotlists.js" async>
  {
  "exchange": "US",
  "colorTheme": "dark",
  "dateRange": "1D",
  "showChart": true,
  "locale": "en",
  "largeChartUrl": "",
  "isTransparent": true,
  "showSymbolLogo": true,
  "showFloatingTooltip": true,
  "plotLineColorGrowing": "rgba(41, 98, 255, 1)",
  "plotLineColorFalling": "rgba(41, 98, 255, 1)",
  "gridLineColor": "rgba(240, 243, 250, 0)",
  "scaleFontColor": "#DBDBDB",
  "belowLineFillColorGrowing": "rgba(41, 98, 255, 0.12)",
  "belowLineFillColorFalling": "rgba(41, 98, 255, 0.12)",
  "belowLineFillColorGrowingBottom": "rgba(41, 98, 255, 0)",
  "belowLineFillColorFallingBottom": "rgba(41, 98, 255, 0)",
  "symbolActiveColor": "rgba(41, 98, 255, 0.12)",
  "width": "400",
  "height": "550"
}
  </script>
</div>
```

## React Component Wrappers

All three embeds work as React components. Pattern:

```jsx
import React, { useEffect, useRef, memo } from 'react';

function TradingViewWidget({ symbol, blockSize, blockColor }) {
  const container = useRef();
  useEffect(() => {
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-crypto-coins-heatmap.js";
    script.type = "text/javascript";
    script.async = true;
    script.innerHTML = JSON.stringify({
      dataSource: "Crypto",
      blockSize: blockSize || "24h_vol_cmc",
      blockColor: blockColor || "change|60",
      // ... rest of the config
    });
    container.current.appendChild(script);
  }, []);
  return <div ref={container} className="tradingview-widget-container">...</div>;
}
export default memo(TradingViewWidget);
```

## Serving locally for headless browsers

```bash
cd C:\Users\germi
python3 -m http.server 8768 &
# Then: http://127.0.0.1:8768/tradingview-crypto-heatmap.html
```

The `file://` protocol returns empty snapshots in headless Chromium. Must serve via HTTP. Default port used in this system: 8768 (the dashboard already binds 8767).
