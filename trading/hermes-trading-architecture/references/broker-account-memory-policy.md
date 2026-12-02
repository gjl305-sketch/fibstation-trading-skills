# Broker Account Memory Policy (2026-06-29)

## Problem
Agent repeatedly failed to recall Moomoo account details across sessions. Root cause: account state was only in Honcho observations (scattered, unstructured) and in-session context (ephemeral). Neither the Memory tool nor Ruflo AgentDB had a structured account summary. Every new session had to re-discover account state from scratch.

## Lesson
**Broker account details are first-class durable facts.** They must be saved to persistent memory (Memory tool) immediately upon discovery — not left in Honcho observations alone.

## What to Save
For each broker/platform, save a structured summary to Memory (target: memory):

```
<Broker> Accounts:
- Paper: <type>, <balance>, <notable positions>
- Live: <type>, <balance>, <status>
- SDK: <package> <version>
- Gateway: <port>, <status>
- Execution role: <e.g., "L2 confirmation → Alpaca for fills">
```

## Where to Save
1. **Memory tool** (target: memory) — primary, survives across sessions, injected every turn
2. **Honcho** — secondary, provides observation-level detail but is NOT a substitute for Memory
3. **Ruflo AgentDB** — optional, for semantic search over account patterns

## Verification Checklist (run at end of any session that touches broker accounts)
- [ ] Memory tool has current account balances for ALL brokers
- [ ] Honcho observations include the latest account state
- [ ] If account state changed (new account, closed account, balance update), Memory is updated BEFORE session ends

## Example Entry
```
Moomoo (2026-06-29):
- Paper SIMULATE: Cash $1M HK + Margin $1,005,352 US (AAPL/SPY pre-loaded)
- Live: FUTUINC US CASH, $0 balance (needs funding)
- SDK: moomoo-api v10.08.6808
- OpenD: port 11111 (currently down)
- Role: L2 confirmation (QUOTE+ORDER_BOOK+BROKER) → Alpaca for execution
```

## Pitfall
Honcho observations are scattered facts ("Moomoo paper Cash account has $1M" appears 8 times). Memory tool is a single structured entry. When the agent needs account state FAST (every session start), Memory tool wins. Don't rely on Honcho search for structured data the agent should "just know."
