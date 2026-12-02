# Group Peer Review Reference

## Validated Pattern

Source session: multi-agent group performance review for Telegram group `-1004429656994`.

### Data sources
- `trade_outcomes.json` — canonical trade history
- `decision_log.jsonl` — source-tagged execution log

### Aggregation rule
Group trades by `agent_id`. If unavailable, infer from symbol/account context:
- BTC/ETH or crypto scanner paths → `alpaca-crypto`
- Default → `alpaca-stocks`

### Per-agent metrics
- `total_trades`, `wins`, `losses`
- `win_rate_pct = wins / total_trades * 100`
- `total_pnl = sum(pnl)`

### Peer review feature
Each agent block includes at least one `peer_review[]` string summarizing performance. That ensures every receiver sees “review each other” output, not only raw stats.

### Delivery boundary
Generators should return JSON only. Delivery should happen separately, ideally through a shared sender or cron job. This keeps tests deterministic and review format reusable.

## Common Output Shape

```json
{
  "group_chat_id": "-1004429656994",
  "generated_at": "2026-07-03T13:40:26.803661",
  "agents": [
    {
      "agent_id": "alpaca-stocks",
      "performance": {
        "total_trades": 421,
        "wins": 184,
        "losses": 234,
        "win_rate_pct": 43.7,
        "total_pnl": -10197.88
      },
      "peer_reviews": [
        "alpaca-stocks reviewed by peer: win_rate=43.7% over 421 trades, P&L=-10197.88"
      ]
    }
  ]
}
```
