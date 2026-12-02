# Live Monitoring & Sell-off Detection Infrastructure

Added 2026-06-06. See `crypto-trading-bot` skill for crypto-specific equivalents.

## Sell-off Detector (Equities)

**Script:** `scripts/sell-off-detector.py`
**Cron:** `sell-off-detector-1min` — `*/1 9-16 * * 1-5` (every minute during market hours)

### Detection Signals
| Signal | Threshold | Action |
|--------|-----------|--------|
| Hard stop | P&L < -5% | Immediate alert |
| Flash crash | Drop >3% in 5 min | Alert + exit suggestion |
| Fast drop | P&L < -3% + accelerating | Alert |
| Gave back | Near breakeven after being up >2% | Alert |
| MACD | Crossunder + 3 consecutive histogram drops | Alert |
| Volume spike | Bar volume > 3x average | Flagged in live feed |

### Behavior
- Silent (no output) when nothing triggers — delivery suppression via `[SILENT]`
- Uses Alpaca REST API directly to get position snapshots
- Reads API keys from `config.yaml` `mcp_servers.alpaca.env` section

## Live Data Feed (WebSocket + Polling Fallback)

**Script:** `scripts/live-data-feed.py`

### Connection Order
1. Try `wss://stream.data.alpaca.markets/v2` (WebSocket v2)
2. Fallback to `wss://stream.data.alpaca.markets/v1` (WebSocket v1)
3. Fallback to HTTP polling via `https://data.alpaca.markets/v2/stocks/snapshots` every 30s

### Subscriptions
- 30 symbols (free tier cap) — auto-populated from:
  - Major indices (QQQ, SPY, AAPL, MSFT, AMZN, GOOGL, TSLA, NVDA, META)
  - Top crypto (BTC/USD, ETH/USD, SOL/USD)
  - Top scanner movers from TradingView API
  - Top crypto movers from CoinGecko

### Channels
- **trades** — real-time trade events (price, size, side)
- **quotes** — bid/ask updates (wide spread alerts > 5%)
- **bars** — 1-minute aggregated bars (volume spike detection > 3x avg)

### Run Command
```bash
python3 -u /c/Users/germi/AppData/Local/hermes/scripts/live-data-feed.py
```

## Crypto Equivalents

All in `crypto-trading-bot` skill:

| Equities | Crypto |
|----------|--------|
| `sell-off-detector-1min` (stop at -5%) | `crypto-stop-monitor-1min` (stop at -8%) |
| market hours only (9-16 ET) | 24/7 |
| Uses Alpaca positions | Uses same (supports crypto pairs) |

## Boot Sequence

Both services launch from `prefill_boot.md` instructions at session start:
```bash
terminal(background=true, command="python3 -u /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py")
terminal(background=true, command="python3 -u /c/Users/germi/AppData/Local/hermes/scripts/live-data-feed.py")
```

For persistence across Windows reboots: add `hermes-autostart.bat` to `shell:startup`.