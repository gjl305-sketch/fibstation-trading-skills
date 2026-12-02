---
name: manual-security-audit
description: Token-free manual service audit when automated scan gated.
---

# Manual Security Audit (scanner-free)

Run when a promised automated scanner is unavailable (renamed, or now gated
behind a paid token) OR when you want a fast, evidence-based pass over a host's
configured services. Do NOT stall or fabricate scanner output — do the manual
audit and report what the automated tool could not cover as an explicitly
"unverified remainder."

## Why this exists

`uvx mcp-scan@latest` was **renamed to `snyk-agent-scan`** and now refuses to
run without a paid `SNYK_TOKEN` (from app.snyk.io). Free automated MCP/skill
scanning is gone. The correct response is a manual, reproducible audit. The
`mcp-security-audit` skill has the full checklist + rubric; this skill is the
application recipe against a Hermes host.

## Locate the configured MCP surface (Hermes)

`~/AppData/Local/hermes/config.yaml` has TWO MCP sections:
- `mcp.servers.<name>` — command/args, or remote `url:` + `auth` header
- `mcp_servers.<name>` — legacy/local servers (command/args/env)
Plus `omniroute.url` (local HTTP gateway).

Grep: `grep -nE "api[_-]?key|secret|token|header|redact_secrets" config.yaml`

## Recipe

1. **Enumerate + classify transports** per server:
   - local `uvx <pip-pkg>` → read-only/low (e.g. `mcp-server-time`)
   - local `npx -y <pkg>` → supply-chain risk if unpinned
   - remote HTTP `url:` → external endpoint (vendor trust + reachability)
   - `enabled: false` → no runtime surface (low)
2. **Probe runtime liveness** of implied services (bash):
   `(echo > /dev/tcp/HOST/PORT) 2>/dev/null && echo UP HOST || echo DOWN`
   A DOWN service is not an active attack surface; note it.
3. **Flag unpinned `npx -y @pkg`** — pulls whatever is latest every spawn
   (Bitwarden-style compromise vector). Recommend `@pkg@<version>`.
4. **Flag plaintext credentials** — a key as a literal in a committed/shared
   config is HIGH; move to env. Check `redact_secrets:` (should be true).
5. **Verify remote endpoints** —
   `curl -s -m 8 -o /dev/null -w "%{http_code} %{remote_ip}" <url>`
   A 401 = host live + validating keys (reachable surface).

## Risk rubric (from mcp-security-audit skill)

Network 30% (unknown domains/data-exfil) · File access 25% (home-dir/path
traversal) · Command exec 25% (shell=True/unsanitized) · Dependencies 15%
(CVEs/unpinned) · Source 5% (unverified maintainer). ≥70 high, 40–69 medium,
<40 low.

## Report shape

1. Per-server table: transport / risk / note.
2. Findings grouped by severity (Critical/High/Medium/Low) with a concrete fix.
3. Explicit "what this manual pass could NOT cover" (CVEs, skill-level
   injection) because the automated tool needs a token — an honest unverified
   remainder, never dressed as a completion claim.

Pairs with `verification-discipline` (only claim what fresh evidence proves)
and `mcp-security-audit` (full checklist + scoring).
