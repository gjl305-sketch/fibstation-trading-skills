# 4-Agent Trading Architecture (2026-06-27)

## Overview
The 4-agent architecture splits trading across dedicated gateway profiles, each responsible for one account/asset-class combination. All agents share the same code base, skills, and dashboard while maintaining independent execution.

## The 4 Agents

| Agent | Profile | Account | Asset Class | Purpose |
|-------|---------|---------|-------------|---------|
| `alpaca-stocks` | hermes-trading | Alpaca paper/live | US equities | Ross scalper, gap scanners |
| `alpaca-crypto` | alpaca-crypto | Alpaca | Crypto 24/7 | Crypto momentum, stop monitors |
| `moomoo-stocks` | moomoo | Moomoo OpenD | US equities | Moomoo SDK stock execution |
| `moomoo-crypto` | moomoo | Moomoo OpenD | Crypto 24/7 | Moomoo SDK crypto execution |

## Shared Infrastructure

### Scripts
All 552 scripts live under `/scripts/` — shared by all 4 agents. No duplication.

### Logs
All trade/scan decisions log to `logs/decision_log.jsonl` with a `source` field:
```json
{"ts": "...", "source": "alpaca-stocks", "symbol": "AAPL", ...}
{"ts": "...", "source": "moomoo-crypto", "symbol": "SOL/USD", ...}
```

### Dashboard v3
Single pane at http://127.0.0.1:8767 showing all 4 agents:
- `/api/agents` — all 4 agent states
- `/api/agents/v2` — live gateway status
- `/api/portfolios` — composite across all accounts
- `/api/agui/events` — SSE live stream

### Skills
All 15 trading skills available to every agent. Each agent loads its primary set on boot and can summon any other on demand.

### Calendar
Every agent loads `market-timestamp-calendar` on boot for session detection.

## Source-Tagged Logging Pattern

Every log entry across all agents must include a `source` field identifying the agent:

```python
log_entry = {
    "ts": datetime.now(timezone.utc).isoformat(),
    "source": "alpaca-stocks",  # REQUIRED — which agent
    "symbol": symbol,
    "action": "enter|exit|scan|skip|stop",
    "price": price,
    "reasoning": "..."
}
```

The dashboard reads `decision_log.jsonl` and can filter by source.

## Pipeline Per Agent

```
alpaca-stocks:   TradingView scan → Moomoo L2 confirm → Alpaca REST execute
alpaca-crypto:   CoinGecko scan → Alpaca crypto data → Alpaca REST execute
moomoo-stocks:   TradingView scan → Moomoo L2 confirm → Moomoo SDK execute
moomoo-crypto:   CoinGecko scan → Moomoo crypto data → Moomoo SDK execute
```

## Universal Bootstrap

Every agent shares `shared/universal/prefill_boot.md` with `[AGENT_NAME]` placeholders. On boot:
1. Load `market-timestamp-calendar` → session detection
2. Load personal.md → identity, tools, focus
3. Verify MCP servers, dashboard, Telegram
4. Check positions, cron health
5. Report status → "What would you like to work on?"