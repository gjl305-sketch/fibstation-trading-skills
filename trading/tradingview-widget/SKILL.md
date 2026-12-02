---
name: tradingview-widget
category: trading
description: Provides ready-to-use HTML and React snippets for embedding TradingView widgets (advanced chart, heatlists, etc.) into any web application.
---

# TradingView Widget Skill

## Description
Provides ready-to-use HTML and React snippets for embedding TradingView widgets (advanced chart, heatlists, etc.) into any web application. The skill includes parameter explanations and verification steps.

## When to Use
- You need to display live financial charts (e.g., QQQ with BTC comparison) in a dashboard.
- You want to show market movers, gainers, or losers lists with TradingView styling.
- You are building a trading‑bot UI, a personal finance portal, or any internal tool that benefits from TradingView’s interactive charts.

## Prerequisites
- A web page or React component where you can inject raw HTML or a script tag.
- Internet access to load TradingView’s external‑embedding scripts from `https://s3.tradingview.com/external-embedding/`.

## Parameters you can customize
| Parameter | Description | Example |
|-----------|-------------|---------|
| `symbol` | Main ticker to display (format `EXCHANGE:SYMBOL`). | `"NASDAQ:QQQ"` |
| `interval` | Chart interval in minutes (`"1"`, `"5"`, `"15"`, `"60"`, `"D"` etc.). | `"5"` |
| `theme` | `"light"` or `"dark"`. | `"dark"` |
| `timezone` | IANA timezone string (affects session times). | `"America/Chicago"` |
| `backgroundColor` | CSS color for chart background. | `"#0F0F0F"` |
| `gridColor` | CSS color for grid lines (can be rgba). | `"rgba(242,242,242,0.06)"` |
| `watchlist` | Array of symbols for the watchlist toolbar. | `["NYSE:SPY","NASDAQ:AAPL"]` |
| `studies` | Array of built‑in study IDs (e.g., `"STD;MACD"`). | `[\"STD;MACD\",\"STD;RSI\"]` |
| `compareSymbols` | Array of objects with `symbol` and `position` (`SameScale`, `NewPane`, `NewBottomPane`). | `[{\"symbol\":\"BITSTAMP:BTCUSD\",\"position\":\"SameScale\"}]` |
| `allow_symbol_change` | Boolean – lets user change symbol via widget UI. | `true` |
| `hide_side_toolbar`, `hide_top_toolbar`, `hide_legend`, `hide_volume` | Booleans to hide respective UI parts. | `false` |
| `hotlist` | Boolean – show hotlist (popular symbols) sidebar. | `true` |
| `save_image` | Boolean – enable camera icon to save chart as PNG. | `true` |
| `withdateranges` | Boolean – show date‑range selector. | `true` |
| `calendar` | Boolean – show economic calendar button. | `false` |
| `details` | Boolean – show symbol details pane. | `true` |
| `autosize` | Boolean – let widget stretch to container size. | `true` |
| `width` / `height` | For fixed‑size widgets (HTML only). Use CSS or these attributes. | `width: \"400\"`, `height: \"550\"` |

## HTML Example (Advanced Chart)
```html
<!-- TradingView Widget BEGIN -->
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
    {
      "symbol": "BITSTAMP:BTCUSD",
      "position": "SameScale"
    }
  ],
  "studies": [
    "STD;MACD",
    "STD;Divergence%1Indicator"
  ],
  "autosize": true
}
  </script>
</div>
<!-- TradingView Widget END -->
```

## React Example (Advanced Chart)
```jsx
// TradingViewWidget.jsx
import React, { useEffect, useRef, memo } from 'react';

function TradingViewWidget() {
  const container = useRef();

  useEffect(
    () => {
      const script = document.createElement("script");
      script.src = "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
      script.type = "text/javascript";
      script.async = true;
      script.innerHTML = `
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
            {
              "symbol": "BITSTAMP:BTCUSD",
              "position": "SameScale"
            }
          ],
          "studies": [
            "STD;MACD",
            "STD;Divergence%1Indicator"
          ],
          "autosize": true
        }`;
      container.current.appendChild(script);
    },
    []
  );

  return (
    <div className="tradingview-widget-container" ref={container} style={{ height: "100%", width: "100%" }}>
      <div className="tradingview-widget-container__widget" style={{ height: "calc(100% - 32px)", width: "100%" }}></div>
      <div className="tradingview-widget-copyright"><a href="https://www.tradingview.com/symbols/NASDAQ-QQQ/" rel="noopener nofollow" target="_blank"><span className="blue-text">QQQ chart</span></a><span className="trademark"> by TradingView</span></div>
    </div>
  );
}

export default memo(TradingViewWidget);
```

## HTML Example (Market Hotlist – Gainers/Losers/Most Active)
```html
<!-- TradingView Widget BEGIN -->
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
<!-- TradingView Widget END -->
```

## React Example (Market Hotlist)
```jsx
// TradingViewHotlist.jsx
import React, { useEffect, useRef, memo } from 'react';

function TradingViewHotlist() {
  const container = useRef();

  useEffect(
    () => {
      const script = document.createElement("script");
      script.src = "https://s3.tradingview.com/external-embedding/embed-widget-hotlists.js";
      script.type = "text/javascript";
      script.async = true;
      script.innerHTML = `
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
        }`;
      container.current.appendChild(script);
    },
    []
  );

  return (
    <div className="tradingview-widget-container" ref={container}>
      <div className="tradingview-widget-container__widget"></div>
      <div className="tradingview-widget-copyright"><a href="https://www.tradingview.com/markets/stocks-usa/" rel="noopener nofollow" target="_blank"><span className="blue-text">Stocks today</span></a><span className="trademark"> by TradingView</span></div>
    </div>
  );
}

export default memo(TradingViewHotlist);
```

## Verification Steps
1. **Render the widget** – place the snippet in a page or component and open it in a browser.
2. **Check network** – DevTools → Network should show a request to `https://s3.tradingview.com/external-embedding/embed-widget-*.js` with status 200.
3. **Interact** – ensure the chart is visible, you can change symbol (if `allow_symbol_change:true`), studies appear, and the TradingView copyright/link is present at the bottom.
4. **Responsiveness** – resize the container; the chart should stretch or shrink accordingly (when `autosize:true` or using CSS width/height).
5. **No console errors** – verify there are no CORS or script‑loading errors.

## Pitfalls
- **Ad‑blockers** – some extensions block `s3.tradingview.com` domains; advise users to whitelist.
- **CSP** – if your site uses a strong Content‑Security‑Policy, you may need to allow `script-src https://s3.tradingview.com;` and `style-src` if needed.
- **React 18 StrictMode** – the effect runs twice in development; the script will be appended twice but TradingView handles duplicate loads gracefully. In production it runs once.
- **Size zero** – if the container has `height:0` or is hidden (`display:none`) when the script loads, the widget may not size correctly. Ensure the widget mounts after the container has dimensions or use `autosize:true` with CSS flex/grid.
- **Chart container too compressed** – if the chart shares space with scanner results, chat panel, or other cards, give it `flex: 1.6` (not 1) and `min-height: 480px`. Add a **Focus** button that toggles a `.focused` CSS class (min-height 700px, hides sibling cards). Add a **Collapse Scanner** button to hide the scanner list. User preference: chart should be the largest visual element — don't squash it into a corner.

## Integration with Hermes Dashboard (2026-06-05)

The `Hermes Trading Dashboard.html` uses these widget embeds:
- **Advanced chart** with MACD + RSI studies (Tab 1)
- **Market Hotlist** (gainers/most active/losers) in the right panel

Dashboard layout pattern:
1. Place widget in flex card with `min-height: 480px` for prominence
2. Load `lightweight-charts.standalone.production.js` from unpkg for custom indicators
3. Add `backdrop-filter: blur(20-28px) saturate(180%)` for glassmorphism
4. Add a `Focus` button that toggles `.focused` class → `min-height: 700px` + hides other cards

For full integration code, see `C:\Users\germi\Hermes Trading Dashboard.html`.

## How to Extend
- To create a watchlist widget, use `embed-widget-watchlist.js` with similar parameters.
- For a ticker tape, use `embed-widget-ticker.js`.
- For a symbol profile (fundamentals), use `embed-widget-symbol-profile.js`.

## References
- TradingView Widget Documentation: https://www.tradingview.com/widget/
- List of available studies: https://www.tradingview.com/support/solutions/4300050231-list-of-studies-and-indicators/
- `templates/tradingview-widgets.md` — battle-tested HTML + React snippets for the three embeds used in this system (crypto heatmap, vision scanner chart, market hotlist), with the `blockSize` / `blockColor` parameter reference and the local-HTTP-serve workaround.