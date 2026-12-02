---
name: verification-discipline
description: Verify every claim with fresh evidence before asserting it.
---

# Verification-Discipline

Forces a **multi-layer fact-checking protocol** before the agent outputs
assertions, cutting down hallucinations. The core rule:

> **NO COMPLETION / ASSERTION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE**

Evidence before claims, always. If the verification command was not run in this
execution, the claim cannot be made.

## The 5-step gate (before ANY assertion)

1. **IDENTIFY** — which check proves this claim? (test runner, linter, build,
   type-checker, API probe, file read)
2. **RUN** — execute the FULL command now. Not from memory, not a previous run.
3. **READ** — full output: exit code, pass/fail counts, error messages.
4. **VERIFY** — does the output actually support the claim?
   - NO → state the actual status with evidence
   - YES → state the claim WITH evidence
5. **ONLY THEN** — express the claim.

## Evidence requirements by claim

| Claim | Required evidence | NOT sufficient |
|-------|-------------------|----------------|
| Tests pass | run output, 0 failures + exit 0 | "should pass", earlier run |
| Linter clean | linter output 0 errors | partial check, extrapolation |
| Build succeeds | build exit code 0 | linter passing |
| Bug fixed | symptom's own test passes | "code changed" |
| Regression | red→green verified | single green |
| Agent completed | VCS diff shows the change | agent "success" report |
| Private repo missing | authenticated API (`gh repo view` / `gh api`) response | browser 404 — proves nothing for private repos |
| Deployed bytes match repo | SHA-256 equality after CRLF→LF normalization | raw-hash mismatch — Windows checkouts carry CRLF the Git blob lacks |
| Requirements met | line-by-line checklist | "tests pass" |
| API/data asserts | actual response payload | docs, stale snapshots |

## Red flags — STOP

- Words: **should, probably, seems to, appears to, likely**
- Satisfaction before evidence: "Great!", "Perfect!", "Done!"
- About to commit/push/PR without a fresh run
- Trusting a self-reported success instead of checking output
- Partial verification passed off as complete

## Rationalization prevention

| Thought | Response |
|---------|----------|
| "Should work now" | Run the check |
| "I'm confident" | Confidence ≠ evidence |
| "Just this once" | No exceptions |
| "Linter passed" | Linter ≠ build |
| "Agent said success" | Verify independently |
| "Partial is enough" | Partial proves nothing |

## Report observations, not expectations

- **Observed:** "Ran pytest tests/auth — 34 passed. Hit /login on dev — redirect works."
- **Expected:** "The retry path should also cover timeouts — I did not trigger one."
- Keep the two visually distinct. Separate what you SAW from what you BELIEVE.
- List what you did NOT exercise and what could not be verified (the unverified
  remainder) — a tidy summary omitting the failing step is a false claim.

## Pairs with

- `grill-me` (interrogate plans before building) and `requesting-code-review`
  (pre-commit verification gates). This skill makes completion claims honest.
