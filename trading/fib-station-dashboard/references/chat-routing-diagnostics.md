# Chat Routing Diagnostics (TDD Failing Test Pattern)

**Class**: Verifying that /api/agent/chat (and A2UI/AG-UI paths) route through real `hermes_profile_runtime` for `hermes-trading` (live Alpaca broker data) instead of mocks or direct OpenRouter.

**When to use**: Task 1 of any "fix A2UI chat real agents" plan, or when dashboard chat returns no `runtimeProfileId` or stale/missing positions like QNME.

## Exact Diagnostic Script (create first — RED phase)
Location: `scripts/diagnose_chat_routing.py` (must match plan verbatim)

```python
import requests
import json

def diagnose():
    url = "http://127.0.0.1:5000/api/agent/chat"
    payload = {"agentId": "hermes-trading", "message": "What is my current Alpaca hermes-trading equity and QNME position?", "history": []}
    r = requests.post(url, json=payload, timeout=30)
    print("Status:", r.status_code)
    data = r.json()
    print("Keys:", list(data.keys()))
    print("Has runtimeProfileId hermes-trading?", "hermes-trading" in str(data))
    print("Has live broker data (QNME or equity)?", "QNME" in str(data) or "equity" in str(data).lower())
    with open("logs/chat_diagnose.json", "w") as f:
        json.dump(data, f, indent=2)
    return data

if __name__ == "__main__":
    diagnose()
```

## Exact Commands to Run (document failure)
```bash
# 1. Curl (plan exact)
curl -s -X POST http://127.0.0.1:5000/api/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"agentId":"hermes-trading","message":"show live positions","history":[]}' | head -c 500

# 2. Python (the "failing test")
python scripts/diagnose_chat_routing.py
```

## Observed Failure Signatures (2026-08-06 execution)
- **Curl success (but slow)**:
  ```
  {"status": "completed", "agentId": "hermes-trading", "runtimeProfileId": "hermes-trading", "response": "From the authoritative broker snapshot for hermes-trading:\n\n**Alpaca Equity:** $7,611.46\n**QNME Position:** 9,600 shares ...", "durationMs": 22852}
  ```
  Live data present (QNME 9600 @ $0.6064 avg, equity $7611) **only** because full profile runtime + broker_context injection ran.

- **Python diagnostic (failure)**:
  `requests.exceptions.ReadTimeout: ... Read timed out. (read timeout=30)`
  (Repeated; 30s insufficient.)

- Other symptoms: `/api/copilot/execute` times out or hardcodes "default"; A2UI bridge.html iframes dead :3001; some paths return text without `runtimeProfileId`.

## Root Cause (captured for future)
`hermes_profile_runtime.chat()` does:
- normalize_profile_id
- resolve home
- build long prompt with broker snapshot JSON
- `subprocess.run([hermes_exe, "-z", prompt, "-t", "skills"], cwd=profile_home, timeout=...)`

This + full skill/MCP load + Alpaca bridge snapshot = 20-25s typical. Clients using 30s timeout see failure even when "working".

## Usage in TDD Flow
1. Write the exact script (failing test) **before** touching server.py or runtime.
2. Run commands; capture stdout + logs/chat_diagnose.json.
3. Update `docs/plans/....md` (Task 1 section) + `docs/plans/routing-audit-*.md`.
4. Internal pair review: spec compliance (exact match? TDD order?) then quality (tight outputs, no invented data).
5. Only then implement (GREEN).

## Related
- fib-station-dashboard SKILL.md "Real-agent routing verification (2026-08-06)"
- references/copilotkit-real-agent-routing-verification.md
- Always assert both runtimeProfileId **and** concrete live tokens (QNME qty/equity numbers) — presence of "positions" text alone is insufficient.

**Verification after fix**: re-run diagnostic; expect <10s duration, no timeout, explicit runtimeProfileId + QNME/equity in every response for hermes-trading agentId.
