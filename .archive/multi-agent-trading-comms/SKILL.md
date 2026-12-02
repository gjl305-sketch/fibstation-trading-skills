---
name: multi-agent-trading-comms
description: Multi-agent trading comms and group review — peer performance posting, shared delivery, artifact assertion, and structured logging for coordinated trading agents.
metadata:
  hermes:
    tags: [trading, multi-agent, telegram, peer-review, comms, automation]
    related_skills: [automated-trading-bot, trading-system-optimization, multi-agent-gateway-architecture]
---

# Multi-Agent Trading Comms

Use when:
- Multiple Hermes trading agents/workers need a shared group review format
- Posting performance, peer reviews, or alerts from scheduled jobs
- Validating delivery via real side effects instead of stdout alone
- Extending review cadence/receivers without rebuilding message formatting each time

## Default Group Review Contract

Target chat id: `-1004429656994` unless overridden.

Required JSON output shape for downstream consumers/tests:
```json
{
  "group_chat_id": "-1004429656994",
  "generated_at": "<ISO timestamp>",
  "agents": [
    {
      "agent_id": "<agent-name>",
      "performance": {
        "total_trades": 0,
        "wins": 0,
        "losses": 0,
        "win_rate_pct": 0.0,
        "total_pnl": 0.0
      },
      "peer_reviews": ["..."]
    }
  ]
}
```

## Side-Effect Assertion Rule

Do not assert success only from stdout. Because this class includes external messaging, the verifiable signal is the actual send result—HTTP status, Telegram `message_id`, or persisted response body.

## Reference Implementations

See `references/group-peer-review.md` for the validated review pattern and common output shapes.
