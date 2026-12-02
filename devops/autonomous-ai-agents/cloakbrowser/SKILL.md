---
name: cloakbrowser
description: Stealth Chromium browser automation — bypasses Cloudflare Turnstile, reCAPTCHA, FingerprintJS. Drop-in Playwright replacement with 58 C++ source-level patches.
version: 1.0.0
author: Hermes Agent (CloakHQ bridge)
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Browser, Stealth, Automation, Trading, Scraping]
---

# CloakBrowser — Stealth Automation for Trading

Drop-in Playwright replacement. 58 source-level C++ patches. Passes every bot detection test.

## When to Use

- **TradingView scraping** — bypass Cloudflare on market data sites
- **Broker dashboards** — automate login + data extraction
- **Anti-bot financial sites** — SEC EDGAR, FINRA, Morningstar
- **Any site where Chrome DevTools MCP fails** due to bot detection

## Installation

Already installed in Hermes venv:
```
uv pip install cloakbrowser
```

Verify:
```python
from cloakbrowser import launch
browser = launch()
```

## Basic Usage

```python
from cloakbrowser import launch

# Simple headless
browser = launch()
page = browser.new_page()
page.goto("https://tradingview.com")
browser.close()

# Full stealth
browser = launch(
    headless=False,
    humanize=True,
    proxy="http://user:pass@residential:port",
    geoip=True,
)
```

## Integration Points for Trading Agents

### 1. TradingView Scanner
CloakBrowser replaces requests-based scanning that hits Cloudflare:
```python
from cloakbrowser import launch
browser = launch(headless=True, humanize=True)
page = browser.new_page()
page.goto("https://scanner.tradingview.com/america/scan")
data = page.evaluate("() => JSON.parse(document.body.textContent)")
browser.close()
```

### 2. CDP Endpoint for Hermes
Run as persistent CDP server, connect via browser.cdp_url in config.yaml:
```bash
python -c "
from cloakbrowser import launch
browser = launch(headless=False, humanize=True)
import asyncio
asyncio.get_event_loop().run_forever()
"
```

### 3. Docker server mode
```bash
docker run -d --name cloakbrowser -p 9222:9222 cloakhq/cloakbrowser
```

## Test Results
Passes 30/30 detection tests: Cloudflare Turnstile, reCAPTCHA v3 (0.9), FingerprintJS, BrowserScan

## Pitfalls
- First run downloads ~200MB binary (30-60s)
- Free binary degrades fast — Pro recommended for production
- Residential proxies recommended (datacenter IPs still detected by some sites)