# App Data (2026-06-05/06): Full Session Deliverables

## What Was Built
1. **Tradier API integration** — quotes, history, options/ORATS via Tradier Brokerage
2. **Market scanner** — `market-gapper-breakout-scanner` (every 3 min, dynamic symbols via TradingView screener API)
3. **Dashboard UI** — `Hermes Trading Dashboard.html` (glassmorphic liquid UI, 7-tab responsive nav with panel show/hide, chart Focus mode, trade controls, auto-loading chat logs from NDJSON, TTS/STT voice)
4. **Dashboard server** — `scripts/dashboard-server.py` (HTTP bridge, logs to `/logs/*.ndjson`, port 8767)
5. **Self-improving-agent** — patched with Platform Assumptions, Dashboard Bridge, Boot-loading, Glassmorphic UI, Responsive Nav, Chart Focus, HTTP Server Binding traps
6. **Crypto trading infrastructure** — all 10 suggestions implemented (MACD scanner, trading bot cron, MTF checker, stop monitor, CoinGecko cache, pair blacklist, live WebSocket)
7. **Live WebSocket data feed** — `scripts/live-data-feed.py` (Alpaca streaming with HTTP polling fallback, 30 symbols)
8. **Sell-off detector** — `scripts/sell-off-detector.py` (1-min cron, -5% hard stop, volume spike, MACD crossunder)
9. **Crypto stop monitor** — `scripts/crypto-stop-monitor.py` (1-min cron 24/7, -8% hard stop for crypto)
10. **CV crypto trading bot scanner** — `scripts/crypto-trading-bot-scanner.py` (5-min cron, MACD filter + buy signals)

## Key Lessons

### Port Binding on Windows
- Python `HTTPServer` on Windows: always use `("127.0.0.1", port)` NOT `("0.0.0.0", port)`
- Orphaned server processes from repeated background launches block ports
- Cleanup: `taskkill /F /PID <pid>` or kill orphaned Hermes background processes via `process(action="kill", session_id="...")`

### Background Process Lifecycle
- Hermes background processes are session-scoped — killed when session/context changes
- Use `python3 -u` for unbuffered output so logs appear immediately
- For persistence: use Windows `shell:startup` with `.bat` files using `pythonw` (no console window)
- Expected exit code -15 = SIGTERM = normal session cleanup

### Skill Updates Applied
| Skill | What Changed |
|-------|-------------|
| self-improving-agent | Added HTTP server binding trap + Dashboard Bridge + Boot-loading + Glassmorphic UI + Responsive Nav + Chart Focus |
| automated-trading-bot | Added `references/live-monitoring-infrastructure.md` covering sell-off detector, live data feed, boot sequence |
| crypto-trading-bot | Created with all 10 crypto suggestions |
| tradier-api | Created with full API reference |
| tradingview-widget | Created with HTML/React embed snippets |
| vision-scanner | Created with hybrid scanner workflow |