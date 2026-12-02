# OmniRoute Cost Per Decision Tracking

## Philosophy

Track cost per useful decision, not merely tokens. A 30× more expensive model that changes zero trades is a waste. A model that saves one disastrous execution may justify escalation.

## Metrics to Track

### Per-Route Cost
- `dailyTotal` from `GET /api/usage/budget`
- Per-model breakdown from `GET /api/usage/analytics`
- Token efficiency: `totalTokens / useful_decisions`

### Decision Quality Signal
- Did the model output change a trade decision?
- Was the output used by the risk layer?
- Did the risk layer reject the output?

### Escalation Justification
An escalation is justified when:
1. Free-tier model output would cause a loss (e.g., missed catalyst, wrong direction)
2. Multiple free-tier models disagree (CONFLICTING_RESEARCH)
3. Market volatility exceeds free-tier confidence bounds (ABNORMAL_VOLATILITY)

## Cost Budgets

| Agent | Daily | Weekly | Monthly |
|---|---|---|---|
| Fib0 | $0.50 | $2.00 | $10.00 |
| Overseer | $5.00 | $20.00 | $100.00 |

## Kill Criteria

Kill a route when:
- Cost per useful decision exceeds threshold
- Model changes zero trades over N cycles
- Output is consistently rejected by risk layer

## Alert Integration

- `ROUTE_ALERT` from `provider_fallback.py` on paid-route activation
- `SILENT_DETERIORATION` on model drift or empty response
- `INFERENCE_UNAVAILABLE` on HTTP 402/429
