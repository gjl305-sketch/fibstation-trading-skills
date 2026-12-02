---
name: omni-free-first-policy
description: Free-first OmniRoute routing policy.
---

# OmniRoute Free-First Policy

## Overview

Fib Station's OmniRoute gateway (`:20128`) must use free/subscription routes first. Paid metered routes are only permitted during defined escalation events and within daily cost budgets.

## Standing Rules

1. **Free-first**: `auto/best-free` is the default route. Never use paid unless escalation is active.
2. **Scoped keys**: Each agent gets its own OmniRoute key with minimal scopes and hard daily/monthly caps.
3. **Never paste keys into chat**: Persist key values in local env store only (`omni_keys.env`).
4. **Daily cap check**: Before any paid route, verify `record_cost()` returns within budget.
5. **Alert on transition**: Any route crossing free→paid must produce a `ROUTE_ALERT` string.
6. **Silent degradation = fatal**: HTTP 402 or 429 must return `INFERENCE_UNAVAILABLE`, never silently behave differently.
7. **Cost per decision**: Track cost per useful decision. If a model costs 30× more but changes zero trades, kill that route.

## Scoped Key Architecture

| Agent | Key Prefix | Scope | Daily Cap | Monthly Cap |
|---|---|---|---|---|
| Fib0 agui/server | `sk-f0c...` | `policy:auto-best-free` | $0.50 | $10.00 |
| Hermes Overseer | `sk-f0c...` | `policy:escalation` | $5.00 | $100.00 |
| Management | `oma_live_...` | `manage`, `self:usage` | — | — |

## Escalation Events

Paid routes are permitted ONLY when one of these events is active:

- `CONFLICTING_RESEARCH` — models disagree on analysis
- `ABNORMAL_VOLATILITY` — market move exceeds threshold
- `PORTFOLIO_RISK` — position sizing exceeds limits
- `FAILED_LOWER_TIER` — free-tier reasoning failed
- `SILENT_DETERIORATION` — deterministic drift detected

Call `trigger_escalation(event, reason)` to activate, `clear_escalation(event)` to deactivate. Check `is_escalation_active()` before allowing any paid route.

## Implementation

### `provider_fallback.py` — `ProviderRouter` class

Key methods:
- `can_use_paid_route()`: Returns `True` only if escalation active AND `_paid_daily_total <= ESCALATION_DAILY_CAP_USD`
- `get_selected_route()`: Overrides default to skip paid routes unless `can_use_paid_route()` is True
- `trigger_escalation(event, reason)`: Adds event to `_escalation_events`, persists state
- `clear_escalation(event)`: Removes event
- `record_cost(route_name, cost_usd)`: Accumulates cost, returns `True` if within budget
- `check_silent_deterioration(route_name, response)`: Returns `SILENT_DETERIORATION` alert string or `None`
- `log_route_transition(from_route, to_route, reason)`: Returns `ROUTE_ALERT` string on paid-route activation

Constants:
- `FREE_DAILY_CAP_USD = 0.50`
- `ESCALATION_DAILY_CAP_USD = 5.00`

### `windows_fib_station_server.py`

Both OmniRoute call sites must return `INFERENCE_UNAVAILABLE` on:
- HTTP 402: `{"error": "INFERENCE_UNAVAILABLE", "detail": "paid cap exceeded; deterministic fallback active"}`
- HTTP 429: `{"error": "INFERENCE_UNAVAILABLE", "detail": "rate limited; free-first policy active"}`

### Env Configuration

```
# C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/.env
OMNIROUTE_API_KEY=<fib0-agui-server key>
# C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/omni_keys.env
FIB0_AGUI_API_KEY=<fib0 key>
HERMES_OVERSEER_API_KEY=<overseer key>
```

## Key Rotation Procedure

1. Revoke exposed key: `DELETE /api/keys/{id}` (management key auth)
2. Create scoped key: `POST /api/keys` with explicit `key`, `scopes`, `dailyUsageLimitUsd`, `weeklyUsageLimitUsd`, `monthlyUsageLimitUsd`
3. Set budget: `POST /api/usage/budget` with `apiKeyId`
4. Persist key to `omni_keys.env` (never chat)
5. Update `.env` `OMNIROUTE_API_KEY`
6. Verify: old key returns HTTP 400, new key works on `/v1/chat/completions` with `auto/best-free`

## Pitfall — `policy:bypass-provider-quota`

A key with `policy:bypass-provider-quota` defeats free-first routing by forcing paid routes even when free is available. Always check key scopes via `GET /api/keys`. Revoke any key with this policy immediately.

## Deterministic Fallback

If paid inference disappears (HTTP 402/429), the system MUST explicitly tell Hermes `INFERENCE_UNAVAILABLE` — deterministic fallback active, not quietly behave differently. This prevents silent model drift where a paid-tier model silently replaces a free-tier model.

## References

- `references/omni-key-rotation-procedure.md` — detailed rotation commands and verification steps
- `references/omni-cost-tracking.md` — cost-per-decision tracking methodology
